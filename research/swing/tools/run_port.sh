#!/bin/bash
# usage: runport.sh LABEL   (main file research/swing/qc/build/main_LABEL.py)
cd /home/user/sp500-futures-research
L=$1; SNAP=/tmp/swing_snap_$L; rm -rf $SNAP; mkdir -p $SNAP
cp $(ls research/swing/qc/sw_*.py | grep -v _main.py) research/swing/tools/grids.py $SNAP/
sha1sum $SNAP/*.py | sed "s|$SNAP/||" > research/swing/registry/frozen/${L}_engine_sha1.txt
X=$(ls $SNAP/*.py | tr "\n" "," | sed "s/,$//")
bash research/swing/tools/run_qc.sh research/swing/qc/build/main_$L.py $L research/swing/results/qc_portfolio_raw.txt $X
echo "PORT $L DONE"
