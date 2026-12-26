#!/bin/bash
PR=$1; BRANCH=$2; TREE=$3
cd "$TREE" || exit 1
bash /c/Users/john4/Claude/Projects/HeyBelfy/sim/runs/notes-1223/swarms/ship.sh "$PR" "$BRANCH" "$TREE" 2>&1 | tail -25
gh pr view "$PR" --repo ricepillow3000/HeyBelfy- --json state -q .state | grep -q MERGED && echo LANDED
