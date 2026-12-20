#!/bin/sh
# Regenerate every count, table, and figure of the mapping: merge new records, genresults, the hybrid strategy
# (seed set and snowballing iterations), genresults again with the new origins, then the other generators, build, and
# the order check. Logs in $TMPDIR/msregen. studies.bib keeps its curated entries; only missing ones are appended.
set -e
cd .
T=${TMPDIR:-/tmp}/msregen; mkdir -p $T
PY=.venv/bin/python
cp studies.bib $T/studies.curated.bib
$PY -I tools/final_merge.py > $T/final_merge.log 2>&1
$PY -I tools/genresults.py > $T/genresults_a.log 2>&1
cp $T/studies.curated.bib studies.bib
$PY -I tools/hybrid_selection.py > $T/hybrid.log 2>&1
$PY -I tools/genresults.py > $T/genresults.log 2>&1
cp studies.bib $T/studies.generated.bib
cp $T/studies.curated.bib studies.bib
$PY -I tools/mergebib_missing.py studies.bib $T/studies.generated.bib --apply >> $T/genresults.log 2>&1
for t in genmap genfunnel mapfigs_v3 genstudies mapdata mapfigs_m12 fixbib_authors genfinal; do
  $PY -I tools/$t.py > $T/$t.log 2>&1 || { echo "FAIL $t"; tail -5 $T/$t.log; exit 1; }
done
tail -1 $T/genresults.log
sh tools/build.sh 2>&1 | tail -2
python3 -I tools/checkorder.py 2>&1 | tail -6
