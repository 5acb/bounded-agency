#!/bin/sh
# Rebuild every output from committed data and the raw logs. Local Python only; no model calls.
set -e
cd "$(dirname "$0")"
for s in i01_thesis i02_m2 i03_s1 i04_incidents i05_hdecl i06_chan i07_multiplicity i08_agentdojo i09_hprov i10_fakes_taint i11_zero_bounds; do
  python3 "$s.py" > "../outputs/${s%%_*}.txt"
done
