#!/bin/bash
# usage: run_recon.sh LABEL...   (LEAN-native reconciliation tests; output results/qc_tests_raw.txt)
cd "$(dirname "$0")/../../.."
S=research/swing/qc
X=$S/sw_lib.py,$S/sw_sig.py,$S/sw_run.py,research/swing/tools/grids.py,$S/sw_xs.py,$S/sw_hr.py
for L in "$@"; do
  bash research/swing/tools/run_qc.sh $S/build/main_$L.py $L research/swing/results/qc_tests_raw.txt $X
done
echo RECON DONE
