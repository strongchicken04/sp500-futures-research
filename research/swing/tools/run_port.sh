#!/bin/bash
# usage: runport.sh LABEL   (main file research/swing/qc/build/main_LABEL.py)
cd /home/user/sp500-futures-research
L=$1; SNAP=/tmp/swing_snap_$L; rm -rf $SNAP; mkdir -p $SNAP
cp research/swing/qc/sw_lib.py research/swing/qc/sw_sig.py research/swing/qc/sw_run.py research/swing/qc/sw_xs.py research/swing/qc/sw_hr.py research/swing/qc/sw_val.py research/swing/qc/sw_port.py research/swing/tools/grids.py $SNAP/
sha1sum $SNAP/*.py | sed "s|$SNAP/||" > research/swing/registry/frozen/${L}_engine_sha1.txt
X=$SNAP/sw_lib.py,$SNAP/sw_sig.py,$SNAP/sw_run.py,$SNAP/grids.py,$SNAP/sw_xs.py,$SNAP/sw_hr.py,$SNAP/sw_val.py,$SNAP/sw_port.py
bash research/swing/tools/run_qc.sh research/swing/qc/build/main_$L.py $L research/swing/results/qc_portfolio_raw.txt $X
echo "PORT $L DONE"
