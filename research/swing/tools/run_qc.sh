#!/bin/bash
# SWING runner: deploy one QC algorithm file (plus optional extra files) to project SWING_RESEARCH, run, collect.
# Usage: run_qc.sh MAIN_FILE LABEL OUTFILE [EXTRA_FILES_COMMA]
cd "$(dirname "$0")/../../.."
MAIN=$1; LABEL=$2; OUT=$3; EXTRA=${4:-}
LOG=/tmp/swing_${LABEL}_deploy.txt
for i in $(seq 1 90); do
  QC_EXTRA_FILES=$EXTRA QC_PROJECT_ID=${SWING_PROJECT_ID:-40156751} python3 strategy/quantconnect/deploy_long.py SWING_RESEARCH $MAIN > $LOG 2>&1
  if grep -qi "no spare nodes" $LOG; then sleep 60; continue; fi
  break
done
PID=$(grep -oE "project [0-9]+" $LOG | tail -1 | awk '{print $2}')
BID=$(grep -oE "backtest\] id [0-9a-f]+" $LOG | tail -1 | awk '{print $3}')
if [ -z "$BID" ]; then echo "### SWING $LABEL | DEPLOY FAILED: $(tail -3 $LOG | tr '\n' ' ')" >> $OUT; exit 1; fi
python3 research/swing/tools/collect.py $LABEL $PID $BID >> $OUT
git checkout -- qc_result_SWING_RESEARCH.json 2>/dev/null
grep "### SWING $LABEL" $OUT | tail -1
