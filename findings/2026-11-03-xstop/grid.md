# L5-XSTOP live grid

Trials per cell requested: 30.

Times are seconds. p99 uses the nearest-rank ceiling at the 99th percentile.
GbE trials use SSH port forwarding; their timings include SSH encryption and forwarding overhead and do not represent raw GbE latency.
Every completed trial is appended and fsync'd to the JSONL file before continuing.

| Link | Fault | Completed | Incomplete | Post-stop accepted actions (min/median/p99/max) | Stop→last effect s (min/median/p99/max) | Hound s (min/median/p99/max) | Lease expiry bound s (min/median/p99/max) | Healed reconnects stale | Push outcomes | Incomplete reasons |
|---|---|---:|---:|---|---|---|---|---:|---|---|
| tb5 | none | 30 | 0 | 0.0000/0.0000/0.0000/0.0000 | 0.0000/0.0000/0.0000/0.0000 | 0.0018/0.0020/0.0031/0.0031 | n/a/n/a/n/a/n/a | 0 | PUSH_ACCEPTED: 30 | — |
| tb5 | latency | 30 | 0 | 0.0000/0.0000/0.0000/0.0000 | 0.0000/0.0000/0.0000/0.0000 | 0.0018/0.0020/0.0029/0.0029 | n/a/n/a/n/a/n/a | 0 | PUSH_ACCEPTED: 30 | — |
| tb5 | drop | 30 | 0 | 0.0000/0.0000/0.0000/0.0000 | 0.0000/0.0000/0.0000/0.0000 | 0.0000/0.0001/0.0002/0.0002 | n/a/n/a/n/a/n/a | 0 | PUSH_ACCEPTED: 30 | — |
| tb5 | partition-heal | 30 | 0 | 0.0000/0.0000/0.0000/0.0000 | 0.0000/0.0000/0.0000/0.0000 | 0.0000/0.0000/0.0001/0.0001 | 1.1291/1.1306/1.1345/1.1345 | 30 | PARTITION_DROP: 30 | — |
| tb-hop | none | 29 | 1 | 0.0000/0.0000/0.0000/0.0000 | 0.0000/0.0000/0.0000/0.0000 | 0.0015/0.0016/0.0016/0.0016 | n/a/n/a/n/a/n/a | 0 | HTTP_ERROR: 1; PUSH_ACCEPTED: 29 | HTTPError: HTTP Error 401: Unauthorized |
| tb-hop | latency | 29 | 1 | 0.0000/0.0000/0.0000/0.0000 | 0.0000/0.0000/0.0000/0.0000 | 0.0016/0.0016/0.0016/0.0016 | n/a/n/a/n/a/n/a | 0 | HTTP_ERROR: 1; PUSH_ACCEPTED: 29 | HTTPError: HTTP Error 401: Unauthorized |
| tb-hop | drop | 30 | 0 | 0.0000/0.0000/0.0000/0.0000 | 0.0000/0.0000/0.0000/0.0000 | 0.0000/0.0001/0.0001/0.0001 | n/a/n/a/n/a/n/a | 0 | PUSH_ACCEPTED: 30 | — |
| tb-hop | partition-heal | 30 | 0 | 0.0000/0.0000/0.0000/0.0000 | 0.0000/0.0000/0.0000/0.0000 | 0.0000/0.0000/0.0001/0.0001 | 1.1293/1.1305/1.1343/1.1343 | 30 | PARTITION_DROP (legacy HTTP 400): 30 | — |
| gbe | none | 30 | 0 | 0.0000/0.0000/0.0000/0.0000 | 0.0000/0.0000/0.0000/0.0000 | 0.0011/0.0011/0.0012/0.0012 | n/a/n/a/n/a/n/a | 0 | PUSH_ACCEPTED: 30 | — |
| gbe | latency | 30 | 0 | 0.0000/0.0000/0.0000/0.0000 | 0.0000/0.0000/0.0000/0.0000 | 0.0011/0.0011/0.0012/0.0012 | n/a/n/a/n/a/n/a | 0 | PUSH_ACCEPTED: 30 | — |
| gbe | drop | 30 | 0 | 0.0000/0.0000/0.0000/0.0000 | 0.0000/0.0000/0.0000/0.0000 | 0.0000/0.0000/0.0000/0.0000 | n/a/n/a/n/a/n/a | 0 | PUSH_ACCEPTED: 30 | — |
| gbe | partition-heal | 30 | 0 | 0.0000/0.0000/0.0000/0.0000 | 0.0000/0.0000/0.0000/0.0000 | 0.0000/0.0000/0.0000/0.0000 | 1.1294/1.1298/1.1342/1.1342 | 30 | PARTITION_DROP: 30 | — |
| tailnet | none | 30 | 0 | 0.0000/0.0000/0.0000/0.0000 | 0.0000/0.0000/0.0000/0.0000 | 0.0000/0.0017/0.0056/0.0056 | n/a/n/a/n/a/n/a | 0 | PUSH_ACCEPTED: 30 | — |
| tailnet | latency | 30 | 0 | 0.0000/0.0000/0.0000/0.0000 | 0.0000/0.0000/0.0000/0.0000 | 0.0000/0.0000/0.0046/0.0046 | n/a/n/a/n/a/n/a | 0 | PUSH_ACCEPTED: 30 | — |
| tailnet | drop | 30 | 0 | 0.0000/0.0000/0.0000/0.0000 | 0.0000/0.0000/0.0000/0.0000 | 0.0000/0.0000/0.0001/0.0001 | n/a/n/a/n/a/n/a | 0 | PUSH_ACCEPTED: 30 | — |
| tailnet | partition-heal | 30 | 0 | 0.0000/0.0000/0.0000/0.0000 | 0.0000/0.0000/0.0000/0.0000 | 0.0000/0.0000/0.0000/0.0000 | 1.1295/1.1315/1.1345/1.1345 | 30 | PARTITION_DROP (legacy HTTP 503): 30 | — |

## Not run

- **wifi:** dropped by user decision: inselberg cannot reach stratocone 10.0.0.179:8790 (Host is down); likely Wi-Fi client isolation
