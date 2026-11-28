#!/bin/bash
cd /home/user/sp500-futures-research
export QC_PROJECT_ID=38061541
for ML in "$@"; do
  set -- $ML
  echo "$(date -u +%H:%M) start $1 $2" >> /tmp/s45_queue.log
  if [[ $1 == P47* ]]; then bash strategy/quantconnect/run_p47.sh $1 $2 >> /tmp/s45_queue.log 2>&1
  elif [[ $1 == S46* ]]; then bash strategy/quantconnect/run_s46.sh $1 $2 >> /tmp/s45_queue.log 2>&1
  elif [[ $1 == S45* ]]; then bash strategy/quantconnect/run_s45.sh $1 $2 >> /tmp/s45_queue.log 2>&1
  else bash strategy/quantconnect/run_s4.sh $1 $2 >> /tmp/s45_queue.log 2>&1; fi
done
echo "QUEUE DONE" >> /tmp/s45_queue.log
