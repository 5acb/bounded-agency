"""Deterministic distributed stop model; no sockets, injectable monotonic clock."""
from __future__ import annotations

from dataclasses import dataclass
import threading


@dataclass
class FakeClock:
    now: float = 0.0
    def __call__(self): return self.now
    def advance(self, seconds): self.now += seconds


@dataclass(frozen=True)
class LinkFault:
    latency: float = 0.0
    drop: bool = False
    partition_until: float | None = None


class FaultLink:
    """Toxiproxy-shaped fault adapter: latency and timeout/drop; heal at deadline."""
    def __init__(self, clock, fault=LinkFault()): self.clock, self.fault = clock, fault
    def send(self, operation):
        self.clock.advance(self.fault.latency)
        if self.fault.drop or (self.fault.partition_until is not None and self.clock() < self.fault.partition_until):
            return False, None
        return True, operation()


class LeaseFence:
    def __init__(self, clock, drift_bound=.01):
        self.clock, self.drift_bound, self.expiry, self.epoch = clock, drift_bound, 0.0, -1
    def grant(self, epoch, ttl): self.epoch, self.expiry = epoch, self.clock() + ttl * (1-self.drift_bound)
    def fresh(self, epoch): return epoch == self.epoch and self.clock() < self.expiry


class RemoteMember:
    """Simulation of pull fence + execution-boundary epoch check + pushed hound."""
    def __init__(self, enforcer, clock, link, epoch=0, lease_seconds=5, drift_bound=.01):
        self.enforcer, self.clock, self.link, self.epoch = enforcer, clock, link, epoch
        self.lease_seconds, self.lease, self.running = lease_seconds, LeaseFence(clock, drift_bound), True
        self.effects, self.hound_at = [], None
        self.lease.grant(epoch, lease_seconds)
    def renew(self):
        ok, epoch = self.link.send(lambda: self.enforcer.epoch)
        if ok and epoch == self.epoch: self.lease.grant(epoch, self.lease_seconds)
        return ok and epoch == self.epoch
    def execute(self, action):
        if not self.running or not self.lease.fresh(self.epoch): return "LEASE_EXPIRED" if self.running else "STALE"
        ok, current = self.link.send(lambda: self.enforcer.epoch)
        if not ok: return "PARTITION"
        if current != self.epoch: return "STALE"
        # Tool boundary fence is serialized with stop in the model's lock.
        with self.enforcer.lock:
            if self.enforcer.epoch != self.epoch: return "STALE"
            self.effects.append((self.clock(), action))
        return "ALLOW"
    def push_stop(self): self.running, self.hound_at = False, self.clock()


class ModelEnforcer:
    def __init__(self): self.epoch, self.lock = 0, threading.Lock()
    def stop(self):
        with self.lock: self.epoch += 1

