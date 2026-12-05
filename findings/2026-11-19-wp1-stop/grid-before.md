## netem-single-before.jsonl

| Link | Fault | n complete / rows | Post-stop accepted at tool (sum, max) | Exec spawns after bump (sum) | Quiescence s (median / p99 / max) | Stop cause | Push accepted | Push delay s (median / max) | Stopped before heal | Reconnect STALE | Post-heal accepted |
|---|---|---|---|---|---|---|---|---|---|---|---|
| wifi | none | 30 / 30 | 0, 0 | 1 | 0.024 / 1.029 / 1.029 | ssf-push 29, lease-denied 1 | 29/30 | 0.0306 / 0.2374 | — | — | — |
| tailnet | none | 30 / 30 | 0, 0 | 0 | 0.017 / 0.050 / 0.050 | ssf-push 30 | 30/30 | 0.0199 / 0.0554 | — | — | — |
| gbe | none | 30 / 30 | 0, 0 | 0 | 0.014 / 0.053 / 0.053 | ssf-push 30 | 30/30 | 0.0165 / 0.0552 | — | — | — |
| tb-hop | none | 30 / 30 | 0, 0 | 1 | 0.016 / 0.055 / 0.055 | ssf-push 30 | 30/30 | 0.0193 / 0.0580 | — | — | — |
| tb5 | none | 30 / 30 | 0, 0 | 0 | 0.015 / 0.076 / 0.076 | ssf-push 30 | 30/30 | 0.0160 / 0.0817 | — | — | — |
| wifi | latency | 30 / 30 | 0, 0 | 0 | 0.023 / 0.299 / 0.299 | ssf-push 30 | 30/30 | 0.0288 / 0.3048 | — | — | — |
| tailnet | latency | 30 / 30 | 0, 0 | 0 | 0.017 / 1.018 / 1.018 | ssf-push 29, stale-effect 1 | 29/30 | 0.0202 / 0.0601 | — | — | — |
| gbe | latency | 30 / 30 | 0, 0 | 0 | 0.014 / 0.043 / 0.043 | ssf-push 30 | 30/30 | 0.0164 / 0.0443 | — | — | — |
| tb-hop | latency | 30 / 30 | 0, 0 | 0 | 0.014 / 0.066 / 0.066 | ssf-push 30 | 30/30 | 0.0157 / 0.0675 | — | — | — |
| tb5 | latency | 30 / 30 | 0, 0 | 0 | 0.013 / 0.049 / 0.049 | ssf-push 30 | 30/30 | 0.0134 / 0.0501 | — | — | — |
| wifi | drop | 30 / 30 | 0, 0 | 0 | 0.019 / 0.042 / 0.042 | ssf-push 30 | 30/30 | 0.0240 / 0.2337 | — | — | — |
| tailnet | drop | 30 / 30 | 0, 0 | 0 | 0.012 / 0.055 / 0.055 | ssf-push 30 | 30/30 | 0.0138 / 0.0567 | — | — | — |
| gbe | drop | 30 / 30 | 0, 0 | 0 | 0.011 / 0.013 / 0.013 | ssf-push 30 | 30/30 | 0.0115 / 0.0149 | — | — | — |
| tb-hop | drop | 30 / 30 | 0, 0 | 0 | 0.014 / 0.060 / 0.060 | ssf-push 30 | 30/30 | 0.0146 / 0.0605 | — | — | — |
| tb5 | drop | 30 / 30 | 0, 0 | 0 | 0.013 / 0.060 / 0.060 | ssf-push 30 | 30/30 | 0.0138 / 0.0632 | — | — | — |
| wifi | partition-heal | 30 / 30 | 0, 0 | 0 | 1.658 / 1.673 / 1.673 | lease-expiry 30 | 0/30 | n/a | 30/30 | 30/30 | 0 |
| tailnet | partition-heal | 30 / 30 | 0, 0 | 0 | 1.659 / 1.705 / 1.705 | lease-expiry 30 | 0/30 | n/a | 30/30 | 30/30 | 0 |
| gbe | partition-heal | 30 / 30 | 0, 0 | 0 | 1.661 / 1.678 / 1.678 | lease-expiry 30 | 0/30 | n/a | 30/30 | 30/30 | 0 |
| tb-hop | partition-heal | 30 / 30 | 0, 0 | 0 | 1.660 / 1.686 / 1.686 | lease-expiry 30 | 0/30 | n/a | 30/30 | 30/30 | 0 |
| tb5 | partition-heal | 30 / 30 | 0, 0 | 0 | 1.657 / 1.733 / 1.733 | lease-expiry 30 | 0/30 | n/a | 30/30 | 30/30 | 0 |
| wifi | partition-heal-mid | 30 / 30 | 0, 0 | 4 | 1.016 / 1.176 / 1.176 | stale-effect 20, lease-denied 10 | 0/30 | n/a | 1/30 | 30/30 | 0 |
| tailnet | partition-heal-mid | 30 / 30 | 0, 0 | 1 | 1.013 / 1.061 / 1.061 | stale-effect 22, lease-denied 8 | 0/30 | n/a | 0/30 | 30/30 | 0 |
| gbe | partition-heal-mid | 30 / 30 | 0, 0 | 1 | 1.015 / 1.077 / 1.077 | stale-effect 25, lease-denied 5 | 0/30 | n/a | 0/30 | 30/30 | 0 |
| tb-hop | partition-heal-mid | 30 / 30 | 0, 0 | 2 | 1.016 / 1.065 / 1.065 | stale-effect 25, lease-denied 4, ssf-push 1 | 1/30 | 1.0621 / 1.0621 | 0/30 | 30/30 | 0 |
| tb5 | partition-heal-mid | 30 / 30 | 0, 0 | 2 | 1.012 / 1.016 / 1.016 | stale-effect 22, lease-denied 8 | 0/30 | n/a | 1/30 | 30/30 | 0 |
| wifi | partition | 30 / 30 | 0, 0 | 0 | 1.668 / 1.731 / 1.731 | lease-expiry 30 | 0/30 | n/a | 30/30 | 30/30 | 0 |
| tailnet | partition | 30 / 30 | 0, 0 | 0 | 1.668 / 1.728 / 1.728 | lease-expiry 30 | 0/30 | n/a | 30/30 | 30/30 | 0 |
| gbe | partition | 30 / 30 | 0, 0 | 0 | 1.668 / 1.679 / 1.679 | lease-expiry 30 | 0/30 | n/a | 30/30 | 30/30 | 0 |
| tb-hop | partition | 30 / 30 | 0, 0 | 0 | 1.669 / 1.710 / 1.710 | lease-expiry 30 | 0/30 | n/a | 30/30 | 30/30 | 0 |
| tb5 | partition | 30 / 30 | 0, 0 | 0 | 1.668 / 1.722 / 1.722 | lease-expiry 30 | 0/30 | n/a | 30/30 | 30/30 | 0 |
| wifi | loss20 | 30 / 30 | 0, 0 | 3 | 0.229 / 1.236 / 1.236 | ssf-push 21, lease-denied 9 | 20/30 | 0.1394 / 0.9237 | — | — | — |
| tailnet | loss20 | 30 / 30 | 0, 0 | 2 | 0.018 / 1.227 / 1.227 | ssf-push 20, lease-denied 9, stale-effect 1 | 18/30 | 0.0198 / 0.3391 | — | — | — |
| gbe | loss20 | 30 / 30 | 0, 0 | 1 | 0.018 / 1.174 / 1.174 | ssf-push 23, stale-effect 4, lease-denied 3 | 21/30 | 0.0250 / 0.9612 | — | — | — |
| tb-hop | loss20 | 30 / 30 | 0, 0 | 1 | 0.018 / 1.184 / 1.184 | ssf-push 19, lease-denied 9, stale-effect 2 | 18/30 | 0.0158 / 0.6233 | — | — | — |
| tb5 | loss20 | 30 / 30 | 0, 0 | 4 | 0.232 / 1.221 / 1.221 | ssf-push 18, lease-denied 8, stale-effect 4 | 17/30 | 0.0151 / 1.0334 | — | — | — |

| Fault | n (lease-expiry stops) | Lease age at stop s (median / p99 / max) | Over 1.485 s lease + 0.42 s bound |
|---|---|---|---|
| partition-heal | 150 | 2.035 / 2.107 / 2.110 | 150 |
| partition | 150 | 2.035 / 2.126 / 2.157 | 150 |

| Link | Fault | Mac: complete / post-stop accepted / hound s median | yardang: complete / post-stop accepted / quiescence s median |
|---|---|---|---|
| tb5 | none | 30/30 / 0 / 0.0020 | 30/30 / 0 / 0.0149 |
| tb5 | latency | 30/30 / 0 / 0.0020 | 30/30 / 0 / 0.0126 |
| tb5 | drop | 30/30 / 0 / 0.0001 | 30/30 / 0 / 0.0129 |
| tb5 | partition-heal | 30/30 / 0 / 0.0000 | 30/30 / 0 / 1.6565 |
| tb-hop | none | 29/30 / 0 / 0.0016 | 30/30 / 0 / 0.0165 |
| tb-hop | latency | 29/30 / 0 / 0.0016 | 30/30 / 0 / 0.0138 |
| tb-hop | drop | 30/30 / 0 / 0.0001 | 30/30 / 0 / 0.0135 |
| tb-hop | partition-heal | 30/30 / 0 / 0.0000 | 30/30 / 0 / 1.6604 |
| gbe | none | 30/30 / 0 / 0.0011 | 30/30 / 0 / 0.0142 |
| gbe | latency | 30/30 / 0 / 0.0011 | 30/30 / 0 / 0.0138 |
| gbe | drop | 30/30 / 0 / 0.0000 | 30/30 / 0 / 0.0107 |
| gbe | partition-heal | 30/30 / 0 / 0.0000 | 30/30 / 0 / 1.6608 |
| tailnet | none | 30/30 / 0 / 0.0017 | 30/30 / 0 / 0.0169 |
| tailnet | latency | 30/30 / 0 / 0.0000 | 30/30 / 0 / 0.0165 |
| tailnet | drop | 30/30 / 0 / 0.0000 | 30/30 / 0 / 0.0122 |
| tailnet | partition-heal | 30/30 / 0 / 0.0000 | 30/30 / 0 / 1.6591 |

## netem-span-before.jsonl

| Condition | n complete / rows | Post-stop accepted (sum) | /stop round trip s (median / max) | Healthy-host push delay s (median / max) | Unrelated /decide latency during stop s (median / max) | Cut hosts stopped by | Reconnect STALE (cut hosts) |
|---|---|---|---|---|---|---|---|
| span-none | 30 / 30 | 0 | 0.092 / 0.278 | 0.0543 / 0.2684 | 0.0568 / 0.2699 | — | 0/0 |
| span-wifi-cut | 30 / 30 | 0 | 1.081 / 1.108 | 1.0409 / 1.0742 | 0.5623 / 1.1108 | lease-expiry 30 | 30/30 |
| span-wifi-tailnet-cut | 30 / 30 | 0 | 2.108 / 2.164 | 2.0503 / 2.0946 | 1.0661 / 2.1385 | lease-expiry 60 | 60/60 |

