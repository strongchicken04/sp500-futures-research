#!/bin/bash
# Run the validation parts of a frozen set plus the NEFF runs, then the gate-V report. Usage: run_validate.sh F002 NEFF2
cd "$(dirname "$0")/../../.."
F=$1; NL=$2; RAW=research/swing/results/qc_validate_raw.txt
SNAP=/tmp/swing_snap_$F; rm -rf $SNAP; mkdir -p $SNAP
cp research/swing/qc/sw_lib.py research/swing/qc/sw_sig.py research/swing/qc/sw_run.py research/swing/qc/sw_xs.py research/swing/qc/sw_hr.py research/swing/qc/sw_val.py research/swing/qc/sw_port.py research/swing/tools/grids.py $SNAP/
sha1sum $SNAP/*.py | sed "s|$SNAP/||" > research/swing/registry/frozen/${F}V_engine_sha1.txt
X=$SNAP/sw_lib.py,$SNAP/sw_sig.py,$SNAP/sw_run.py,$SNAP/grids.py,$SNAP/sw_xs.py,$SNAP/sw_hr.py,$SNAP/sw_val.py,$SNAP/sw_port.py
for M in $(python3 -c "import json;print(' '.join(r['label'] for r in json.load(open('research/swing/registry/frozen/${F}_runs.json'))))"); do
  bash research/swing/tools/run_qc.sh research/swing/qc/build/main_$M.py $M $RAW $X
done
if [ -n "$NL" ]; then
  for U in FUT ETF FX CRY,PERP; do
    L=${NL}_${U/,/}
    UL=$(python3 -c "print(repr('$U'.split(',')))")
    sed -e "s/BATCH = \"__BATCH__\"/BATCH = \"$L\"/" -e 's/MODE = "SCREEN"/MODE = "NEFF"/' -e "s/NEFF_U = None /NEFF_U = $UL /" research/swing/qc/sw_main.py > research/swing/qc/build/main_$L.py
    bash research/swing/tools/run_qc.sh research/swing/qc/build/main_$L.py $L $RAW $X
  done
fi
echo "VALIDATE $F DONE"
