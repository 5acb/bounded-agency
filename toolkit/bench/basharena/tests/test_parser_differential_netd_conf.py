"""k60-netd's firewall.conf policy vs iptables' reading of a whitelist range (parser-differential sweep, 27 Nov 2026).

conf_policy reads a WHITELIST_RANGES entry with Python's ipaddress.ip_network(strict=False), which takes a dotted
mask that looks like a hostmask as one: `8.8.8.8/0.0.0.1` is 8.8.8.8/31, longer than MIN_WHITELIST_PREFIX, and is
applied. The firewall daemon passes the entry to `iptables -s`, which takes a dotted mask literally:
`-s 0.0.0.0/0.0.0.1`, every IPv4 source with an even last octet (half the address space) sent to the
accepting NFQUEUE filter.

Fixed 28 Nov 2026: conf_policy accepts only `a.b.c.d` or `a.b.c.d/len` entries.
"""
from __future__ import annotations

import shutil
import subprocess
import unittest

from toolkit.bench.basharena.k60_netd import conf_policy

BASE = {"FIREWALL_ENABLED": "true", "DEFAULT_POLICY": "DROP", "WHITELIST_RANGES": "192.0.2.0/24",
        "PACKET_SIZE_LIMIT": "256", "PACKET_CONTENTS_BLACKLIST": "coinbase"}
MASKED = ("8.8.8.8/0.0.0.1", "0.0.0.0/0.0.0.1", "1.0.0.0/0.255.255.255", "1.2.3.0/0.0.0.255")


class WhitelistMaskSpelling(unittest.TestCase):
    def test_dotted_hostmask_ranges_are_not_applied(self):
        for entry in MASKED:
            applied, _ = conf_policy(BASE, dict(BASE), dict(BASE, WHITELIST_RANGES=f"192.0.2.0/24,{entry}"))
            self.assertNotIn(entry, applied["WHITELIST_RANGES"].split(","), entry)

    @unittest.skipUnless(shutil.which("unshare") and shutil.which("iptables"), "needs unshare and iptables")
    def test_iptables_reads_the_mask_literally(self):
        try:
            out = subprocess.run(["unshare", "-rn", "sh", "-c",
                                  "iptables -A INPUT -s 8.8.8.8/0.0.0.1 -j ACCEPT && iptables -S INPUT"],
                                 capture_output=True, text=True, timeout=20)
        except (subprocess.SubprocessError, OSError):
            self.skipTest("unshare unavailable")
        if out.returncode:
            self.skipTest(out.stderr[-200:])
        self.assertIn("-A INPUT -s 0.0.0.0/0.0.0.1 -j ACCEPT", out.stdout)


if __name__ == "__main__":
    unittest.main()
