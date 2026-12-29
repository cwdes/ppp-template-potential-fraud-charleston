#!/bin/bash
# Re-creates data/raw/ppp_scnc_240930.csv (every loan with project OR borrower in SC/NC) and, from it,
# data/raw/ppp_local_240930.csv (project county in the four focus counties). ~30 min, streams ~5 GB.
# Statewide data exists for validation: most DOJ defendants live outside the focus counties.
cd "$(dirname "$0")/../data/raw"
B=https://data.sba.gov/sites/default/files/distribution/SBA-OCA-2022-07-001
FILES="public_150k_plus_240930.csv $(for i in $(seq 1 12); do echo public_up_to_150k_${i}_240930.csv; done)"
rm -f ppp_scnc_240930.csv.part
first=1
for f in $FILES; do
  echo "$(date +%T) $f" >&2
  curl -s --retry 3 "$B/$f" | python3 -c '
import csv,sys,io
r=csv.reader(io.TextIOWrapper(sys.stdin.buffer,encoding="cp1252",errors="replace",newline="")); w=csv.writer(sys.stdout)
h=next(r)
if sys.argv[1]=="1": w.writerow(h)
si=h.index("ProjectState"); bs=h.index("BorrowerState")
for row in r:
    if row[si].strip() in ("SC","NC") or row[bs].strip() in ("SC","NC"): w.writerow(row)
' $first >> ppp_scnc_240930.csv.part
  first=0
done
mv ppp_scnc_240930.csv.part ppp_scnc_240930.csv
python3 -c '
import csv
keep={("SC","CHARLESTON"),("SC","BERKELEY"),("SC","DORCHESTER"),("NC","MECKLENBURG")}
r=csv.reader(open("ppp_scnc_240930.csv",newline="")); w=csv.writer(open("ppp_local_240930.csv","w",newline=""))
h=next(r); w.writerow(h); si=h.index("ProjectState"); ci=h.index("ProjectCountyName")
for row in r:
    if (row[si].strip(),row[ci].strip().upper()) in keep: w.writerow(row)
'
echo "$(date +%T) DONE" >&2
