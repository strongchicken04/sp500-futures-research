#!/bin/bash
# usage: run_recon.sh LABEL...   (LEAN-native reconciliation tests; output results/qc_tests_raw.txt)
cd "$(dirname "$0")/../../.."
S=research/swing/qc
SNAP=/tmp/swing_snap_recon_$$; rm -rf $SNAP; mkdir -p $SNAP
cp $(ls research/swing/qc/sw_*.py | grep -v _main.py | grep -v sw_recon) research/swing/tools/grids.py $SNAP/
X=$(ls $SNAP/*.py | tr "\n" "," | sed "s/,$//")
for L in "$@"; do
  bash research/swing/tools/run_qc.sh $S/build/main_$L.py $L research/swing/results/qc_tests_raw.txt $X
done
echo RECON DONE
