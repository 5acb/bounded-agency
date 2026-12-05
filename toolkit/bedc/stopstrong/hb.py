"""Local work of a remote executor's child (T4): heartbeat lines stamped with the host's real
CLOCK_MONOTONIC (the wrapper removes the skew shim from this process) every 20 ms until killed."""
import os
import sys
import time

fd = os.open(os.path.join(sys.argv[1], f"{os.getpid()}.hb"), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
while True:
    os.write(fd, f"{time.monotonic_ns()}\n".encode())
    time.sleep(0.02)
