#!/bin/bash
# run all parts of a registered batch sequentially, then ingest. Usage: run_batch.sh B
cd "$(dirname "$0")/../../.."
B=$1; MODE=${2:-}; RAW=research/swing/results/qc_batches_raw.txt
SNAP=/tmp/swing_snap_$B$MODE; rm -rf $SNAP; mkdir -p $SNAP      # engine snapshot: later edits cannot leak into running parts
cp research/swing/qc/sw_lib.py research/swing/qc/sw_sig.py research/swing/qc/sw_run.py research/swing/qc/sw_xs.py research/swing/qc/sw_hr.py research/swing/qc/sw_val.py research/swing/tools/grids.py $SNAP/
sha1sum $SNAP/*.py | sed "s|$SNAP/||" > research/swing/registry/batches/${B}${MODE:+E}_engine_sha1.txt
X=$SNAP/sw_lib.py,$SNAP/sw_sig.py,$SNAP/sw_run.py,$SNAP/grids.py,$SNAP/sw_xs.py,$SNAP/sw_hr.py,$SNAP/sw_val.py
for M in $(python3 -c "import json;print(' '.join(p[0] for p in json.load(open('research/swing/registry/batches/${B}_runs.json'))[-1]['parts']))"); do
  bash research/swing/tools/run_qc.sh research/swing/qc/build/main_$M.py $M $RAW $X
done
python3 research/swing/tools/ingest.py $B $RAW $MODE
echo "BATCH $B DONE"
