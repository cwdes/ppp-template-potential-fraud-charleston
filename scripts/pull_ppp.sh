#!/bin/bash
# Re-creates data/raw/ppp_scnc_240930.csv (every loan with project OR borrower in SC/NC) and, from it,
# data/raw/ppp_local_240930.csv (project county in the four focus counties). ~30 min, streams ~5 GB.
# Statewide data exists for validation: most DOJ defendants live outside the focus counties.
#
# Fails loudly: any failed download, missing column or short result stops the script, and nothing is
# promoted from its .part file. Env overrides (for testing): PPP_BASE_URL, PPP_MIN_ROWS.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$ROOT/data/raw"
cd "$ROOT/data/raw"
B=${PPP_BASE_URL:-https://data.sba.gov/sites/default/files/distribution/SBA-OCA-2022-07-001}
EXPECTED=409241                      # SC+NC rows in the 2024-09-30 release, as analysed
MIN_ROWS=${PPP_MIN_ROWS:-400000}     # refuse to promote anything much smaller
FILES="public_150k_plus_240930.csv $(for i in $(seq 1 12); do echo public_up_to_150k_${i}_240930.csv; done)"
rm -f ppp_scnc_240930.csv.part ppp_local_240930.csv.part
first=1
for f in $FILES; do
  echo "$(date +%T) $f" >&2
  # -f: an HTTP error is a failure, not a page of HTML; pipefail carries curl's exit status through the pipe.
  curl -sSf --retry 3 "$B/$f" | python3 -c '
import csv,sys,io
r=csv.reader(io.TextIOWrapper(sys.stdin.buffer,encoding="cp1252",errors="replace",newline="")); w=csv.writer(sys.stdout)
h=next(r, None)
if not h or "ProjectState" not in h or "BorrowerState" not in h:
    sys.exit(f"{sys.argv[2]}: missing header or ProjectState/BorrowerState column")
if sys.argv[1]=="1": w.writerow(h)
si=h.index("ProjectState"); bs=h.index("BorrowerState"); n=0
for row in r:
    n+=1
    if row[si].strip() in ("SC","NC") or row[bs].strip() in ("SC","NC"): w.writerow(row)
if n==0: sys.exit(f"{sys.argv[2]}: no data rows")
' $first "$f" >> ppp_scnc_240930.csv.part
  first=0
done
rows=$(($(wc -l < ppp_scnc_240930.csv.part) - 1))   # approximate: quoted newlines would add lines
if [ "$rows" -lt "$MIN_ROWS" ]; then
  echo "Only $rows SC/NC rows (minimum $MIN_ROWS); left in ppp_scnc_240930.csv.part, not promoted" >&2
  exit 1
fi
[ "$rows" -eq "$EXPECTED" ] || echo "Note: $rows SC/NC lines, analysis used $EXPECTED rows" >&2
mv ppp_scnc_240930.csv.part ppp_scnc_240930.csv
python3 -c '
import csv
keep={("SC","CHARLESTON"),("SC","BERKELEY"),("SC","DORCHESTER"),("NC","MECKLENBURG")}
r=csv.reader(open("ppp_scnc_240930.csv",newline="")); w=csv.writer(open("ppp_local_240930.csv.part","w",newline=""))
h=next(r); w.writerow(h); si=h.index("ProjectState"); ci=h.index("ProjectCountyName")
for row in r:
    if (row[si].strip(),row[ci].strip().upper()) in keep: w.writerow(row)
'
mv ppp_local_240930.csv.part ppp_local_240930.csv
echo "$(date +%T) DONE: $rows SC/NC rows" >&2
