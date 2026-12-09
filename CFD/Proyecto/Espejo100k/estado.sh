#!/bin/bash
cd "$(dirname "$0")" || exit 1
squeue -u "$USER"
df -h .
for f in uc-*.log; do
    [[ -f "$f" ]] || continue
    id=${f#uc-}; id=${id%.log}
    echo "----- $f -----"
    sacct -X -j "$id" --format=JobID,JobName,State,Elapsed,ExitCode
    tail -5 "$f"
done
