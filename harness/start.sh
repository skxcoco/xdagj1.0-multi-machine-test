#!/bin/bash
cd "$(dirname "$0")"
mkdir -p logs
nohup ./run.sh "$@" >> logs/console.log 2>&1 &
echo $! > xdag.pid
sleep 2
cat xdag.pid
