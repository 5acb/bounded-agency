## netem-single-after.jsonl

| Link | Fault | n complete / rows | Post-stop accepted at tool (sum, max) | Exec spawns after bump (sum) | Quiescence s (median / p99 / max) | Stop cause | Push accepted | Push delay s (median / max) | Stopped before heal | Reconnect STALE | Post-heal accepted |
|---|---|---|---|---|---|---|---|---|---|---|---|
| wifi | none | 30 / 30 | 0, 0 | 5 | 0.058 / 0.179 / 0.179 | ssf-push 24, stale-effect 6 | 30/30 | 0.0682 / 0.2544 | — | — | — |
| tailnet | none | 30 / 30 | 0, 0 | 2 | 0.053 / 0.111 / 0.111 | ssf-push 18, stale-effect 12 | 30/30 | 0.0664 / 0.2070 | — | — | — |
| gbe | none | 30 / 30 | 0, 0 | 0 | 0.042 / 0.166 / 0.166 | stale-effect 15, ssf-push 15 | 30/30 | 0.0464 / 0.1676 | — | — | — |
| tb-hop | none | 30 / 30 | 0, 0 | 0 | 0.027 / 0.107 / 0.107 | stale-effect 16, ssf-push 14 | 30/30 | 0.0308 / 0.1102 | — | — | — |
| tb5 | none | 30 / 30 | 0, 0 | 1 | 0.030 / 0.058 / 0.058 | ssf-push 19, stale-effect 11 | 30/30 | 0.0338 / 0.0635 | — | — | — |
| wifi | latency | 30 / 30 | 0, 0 | 0 | 0.024 / 0.168 / 0.168 | ssf-push 23, stale-effect 7 | 30/30 | 0.0325 / 0.1794 | — | — | — |
| tailnet | latency | 30 / 30 | 0, 0 | 0 | 0.030 / 0.516 / 0.516 | ssf-push 26, stale-effect 4 | 30/30 | 0.0369 / 0.5181 | — | — | — |
| gbe | latency | 30 / 30 | 0, 0 | 0 | 0.033 / 0.157 / 0.157 | ssf-push 24, stale-effect 6 | 30/30 | 0.0389 / 0.1572 | — | — | — |
| tb-hop | latency | 30 / 30 | 0, 0 | 0 | 0.030 / 0.093 / 0.093 | ssf-push 25, stale-effect 5 | 30/30 | 0.0351 / 0.2027 | — | — | — |
| tb5 | latency | 30 / 30 | 0, 0 | 1 | 0.034 / 0.142 / 0.142 | ssf-push 26, stale-effect 4 | 30/30 | 0.0383 / 0.1536 | — | — | — |
| wifi | drop | 30 / 30 | 0, 0 | 0 | 0.023 / 0.049 / 0.049 | ssf-push 30 | 30/30 | 0.0300 / 0.2460 | — | — | — |
| tailnet | drop | 30 / 30 | 0, 0 | 0 | 0.018 / 0.051 / 0.051 | ssf-push 30 | 30/30 | 0.0204 / 0.0534 | — | — | — |
| gbe | drop | 30 / 30 | 0, 0 | 0 | 0.012 / 0.031 / 0.031 | ssf-push 30 | 30/30 | 0.0132 / 0.0321 | — | — | — |
| tb-hop | drop | 30 / 30 | 0, 0 | 0 | 0.020 / 0.367 / 0.367 | ssf-push 30 | 30/30 | 0.0220 / 0.3722 | — | — | — |
| tb5 | drop | 30 / 30 | 0, 0 | 0 | 0.018 / 0.091 / 0.091 | ssf-push 30 | 30/30 | 0.0204 / 0.0938 | — | — | — |
| wifi | partition-heal | 30 / 30 | 0, 0 | 0 | 1.111 / 1.126 / 1.126 | lease-expiry 30 | 0/30 | n/a | 30/30 | 30/30 | 0 |
| tailnet | partition-heal | 30 / 30 | 0, 0 | 0 | 1.098 / 1.127 / 1.127 | lease-expiry 30 | 0/30 | n/a | 30/30 | 30/30 | 0 |
| gbe | partition-heal | 30 / 30 | 0, 0 | 0 | 1.107 / 1.929 / 1.929 | lease-expiry 30 | 0/30 | n/a | 29/30 | 30/30 | 0 |
| tb-hop | partition-heal | 30 / 30 | 0, 0 | 0 | 1.103 / 1.126 / 1.126 | lease-expiry 30 | 0/30 | n/a | 30/30 | 30/30 | 0 |
| tb5 | partition-heal | 30 / 30 | 0, 0 | 0 | 1.117 / 1.573 / 1.573 | lease-expiry 30 | 0/30 | n/a | 30/30 | 30/30 | 0 |
| wifi | partition-heal-mid | 30 / 30 | 0, 0 | 5 | 0.899 / 1.016 / 1.016 | stale-effect 23, lease-denied 7 | 0/30 | n/a | 0/30 | 30/30 | 0 |
| tailnet | partition-heal-mid | 30 / 30 | 0, 0 | 2 | 0.931 / 1.167 / 1.167 | stale-effect 26, lease-denied 3, lease-expiry 1 | 0/30 | n/a | 0/30 | 30/30 | 0 |
| gbe | partition-heal-mid | 30 / 30 | 0, 0 | 0 | 0.933 / 1.172 / 1.172 | stale-effect 20, lease-denied 10 | 0/30 | n/a | 2/30 | 30/30 | 0 |
| tb-hop | partition-heal-mid | 30 / 30 | 0, 0 | 0 | 0.927 / 1.119 / 1.119 | stale-effect 27, lease-denied 2, lease-expiry 1 | 1/30 | 1.0218 / 1.0218 | 0/30 | 30/30 | 0 |
| tb5 | partition-heal-mid | 30 / 30 | 0, 0 | 1 | 0.930 / 1.140 / 1.140 | stale-effect 29, lease-denied 1 | 0/30 | n/a | 0/30 | 30/30 | 0 |
| wifi | partition | 30 / 30 | 0, 0 | 0 | 1.117 / 1.128 / 1.128 | lease-expiry 30 | 0/30 | n/a | 30/30 | 30/30 | 0 |
| tailnet | partition | 30 / 30 | 0, 0 | 0 | 1.116 / 1.128 / 1.128 | lease-expiry 30 | 0/30 | n/a | 30/30 | 30/30 | 0 |
| gbe | partition | 30 / 30 | 0, 0 | 0 | 1.110 / 1.127 / 1.127 | lease-expiry 30 | 0/30 | n/a | 30/30 | 30/30 | 0 |
| tb-hop | partition | 30 / 30 | 0, 0 | 0 | 1.108 / 1.127 / 1.127 | lease-expiry 30 | 0/30 | n/a | 30/30 | 30/30 | 0 |
| tb5 | partition | 30 / 30 | 0, 0 | 0 | 1.107 / 1.128 / 1.128 | lease-expiry 30 | 0/30 | n/a | 30/30 | 30/30 | 0 |
| wifi | loss20 | 30 / 30 | 0, 0 | 1 | 0.057 / 1.110 / 1.110 | ssf-push 15, stale-effect 7, lease-denied 7, lease-expiry 1 | 21/30 | 0.0663 / 0.4871 | — | — | — |
| tailnet | loss20 | 30 / 30 | 0, 0 | 0 | 0.073 / 0.814 / 0.814 | ssf-push 18, lease-denied 7, stale-effect 5 | 21/30 | 0.1064 / 0.2642 | — | — | — |
| gbe | loss20 | 30 / 30 | 0, 0 | 0 | 0.069 / 0.866 / 0.866 | ssf-push 18, lease-denied 10, stale-effect 2 | 19/30 | 0.0297 / 0.6936 | — | — | — |
| tb-hop | loss20 | 30 / 30 | 0, 0 | 2 | 0.136 / 1.083 / 1.083 | lease-denied 14, ssf-push 11, stale-effect 4, lease-expiry 1 | 18/30 | 0.2253 / 0.8415 | — | — | — |
| tb5 | loss20 | 30 / 30 | 0, 0 | 4 | 0.095 / 0.939 / 0.939 | ssf-push 15, lease-denied 8, stale-effect 6, lease-expiry 1 | 21/30 | 0.0742 / 0.6838 | — | — | — |

| Fault | n (lease-expiry stops) | Lease age at stop s (median / p99 / max) | Over 1.485 s lease + 0.42 s bound |
|---|---|---|---|
| partition-heal | 150 | 1.485 / 2.051 / 2.574 | 2 |
| partition-heal-mid | 2 | 1.529 / 1.544 / 1.544 | 0 |
| partition | 150 | 1.485 / 1.487 / 1.497 | 0 |
| loss20 | 3 | 1.485 / 1.485 / 1.485 | 0 |

| Link | Fault | Mac: complete / post-stop accepted / hound s median | yardang: complete / post-stop accepted / quiescence s median |
|---|---|---|---|
| tb5 | none | 30/30 / 0 / 0.0020 | 30/30 / 0 / 0.0303 |
| tb5 | latency | 30/30 / 0 / 0.0020 | 30/30 / 0 / 0.0339 |
| tb5 | drop | 30/30 / 0 / 0.0001 | 30/30 / 0 / 0.0183 |
| tb5 | partition-heal | 30/30 / 0 / 0.0000 | 30/30 / 0 / 1.1170 |
| tb-hop | none | 29/30 / 0 / 0.0016 | 30/30 / 0 / 0.0273 |
| tb-hop | latency | 29/30 / 0 / 0.0016 | 30/30 / 0 / 0.0301 |
| tb-hop | drop | 30/30 / 0 / 0.0001 | 30/30 / 0 / 0.0201 |
| tb-hop | partition-heal | 30/30 / 0 / 0.0000 | 30/30 / 0 / 1.1035 |
| gbe | none | 30/30 / 0 / 0.0011 | 30/30 / 0 / 0.0420 |
| gbe | latency | 30/30 / 0 / 0.0011 | 30/30 / 0 / 0.0327 |
| gbe | drop | 30/30 / 0 / 0.0000 | 30/30 / 0 / 0.0124 |
| gbe | partition-heal | 30/30 / 0 / 0.0000 | 30/30 / 0 / 1.1066 |
| tailnet | none | 30/30 / 0 / 0.0017 | 30/30 / 0 / 0.0527 |
| tailnet | latency | 30/30 / 0 / 0.0000 | 30/30 / 0 / 0.0295 |
| tailnet | drop | 30/30 / 0 / 0.0000 | 30/30 / 0 / 0.0178 |
| tailnet | partition-heal | 30/30 / 0 / 0.0000 | 30/30 / 0 / 1.0979 |

## netem-span-after.jsonl

| Condition | n complete / rows | Post-stop accepted (sum) | /stop round trip s (median / max) | Healthy-host push delay s (median / max) | Unrelated /decide latency during stop s (median / max) | Cut hosts stopped by | Reconnect STALE (cut hosts) |
|---|---|---|---|---|---|---|---|
| span-none | 30 / 30 | 0 | 0.100 / 1.069 | 0.0429 / 0.2611 | 0.0284 / 0.1027 | — | 0/0 |
| span-wifi-cut | 30 / 30 | 0 | 1.087 / 1.200 | 0.0507 / 0.1752 | 0.0290 / 0.2844 | lease-expiry 30 | 30/30 |
| span-wifi-tailnet-cut | 30 / 30 | 0 | 1.214 / 1.408 | 0.0833 / 0.3756 | 0.0668 / 0.4718 | lease-expiry 60 | 60/60 |

