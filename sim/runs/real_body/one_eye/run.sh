set -u
PY=${PY:-../../.venv/Scripts/python.exe}
BASE_COMMIT=${BASE_COMMIT:-ab05dde}
cd "$(dirname "$0")/.."
OUT=one_eye
ONE=$OUT/body_36in_one_eye.json
TWO=$OUT/body_36in_two_eyes.json
stage=${1:-all}

if [ "$stage" = bodies ] || [ "$stage" = all ]; then
  sha256sum real_body_brain.json | tee $OUT/brain_sha256.txt
  $PY $OUT/make_body.py $ONE false < /dev/null
  $PY $OUT/make_body.py $TWO true < /dev/null
  git diff --exit-code -- $ONE $TWO && echo "36 inch bodies match the saved ones"
fi

if [ "$stage" = tests ] || [ "$stage" = all ]; then
  $PY -m pytest -q -p no:cacheprovider test_real_body.py test_laptop_never_checks.py ../../../hardware/prototype-1/laptop/test_sim_brain.py < /dev/null 2>&1 | tail -3 | tee $OUT/tests.txt
fi

if [ "$stage" = guard ] || [ "$stage" = all ]; then
  BASE=$(mktemp -d)/base
  git worktree add --detach "$BASE" "$BASE_COMMIT" > /dev/null 2>&1
  cp score.py "$BASE/sim/runs/real_body/score.py"
  : > $OUT/guard_result.txt
  for body in 36in twin28; do
    (cd "$BASE/sim/runs/real_body" && BODY="$OLDPWD/$OUT/body_${body}_two_eyes.json" $PY score.py practice < /dev/null) > $OUT/guard_${body}_base.txt 2>&1
    BODY=$OUT/body_${body}_two_eyes.json $PY score.py practice < /dev/null > $OUT/guard_${body}_new.txt 2>&1
    if diff <(tail -n +2 $OUT/guard_${body}_base.txt) <(tail -n +2 $OUT/guard_${body}_new.txt); then
      echo "$body two eyes: every printed number the same before ($BASE_COMMIT) and after" | tee -a $OUT/guard_result.txt
    else
      echo "$body two eyes: CHANGED" | tee -a $OUT/guard_result.txt
    fi
  done
  git worktree remove --force "$BASE"
fi

if [ "$stage" = practice ] || [ "$stage" = all ]; then
  BODY=$TWO $PY $OUT/why.py < /dev/null > $OUT/practice_why_two_eyes.txt 2>&1
  BODY=$ONE $PY $OUT/why.py < /dev/null > $OUT/practice_why_one_eye.txt 2>&1
  for f in wall far front; do BODY=$ONE FILL=$f $PY $OUT/why.py < /dev/null > $OUT/practice_why_one_eye_$f.txt 2>&1; done
  BODY=$TWO HOUSES=10240-10439 $PY $OUT/why.py < /dev/null > $OUT/practice200_why_two_eyes.txt 2>&1
  BODY=$ONE HOUSES=10240-10439 $PY $OUT/why.py < /dev/null > $OUT/practice200_why_one_eye.txt 2>&1
  BODY=$ONE FILL=front HOUSES=10240-10439 $PY $OUT/why.py < /dev/null > $OUT/practice200_why_one_eye_front.txt 2>&1
  BODY=$ONE $PY score.py practice judged < /dev/null > $OUT/practice_score_one_eye.txt 2>&1
  BODY=$TWO $PY score.py practice judged < /dev/null > $OUT/practice_score_two_eyes.txt 2>&1
  grep -h "trips" $OUT/practice*_why_*.txt $OUT/practice_score_*.txt
fi

if [ "$stage" = side ] || [ "$stage" = all ]; then
  for f in wall far front; do BODY=$OUT/body_twin28_one_eye.json FILL=$f $PY $OUT/why.py < /dev/null > $OUT/side_twin28_why_one_eye_$f.txt 2>&1; done
  BODY=$OUT/body_twin28_one_eye.json $PY score.py practice judged < /dev/null > $OUT/side_twin28_score_one_eye.txt 2>&1
  grep -h "trips" $OUT/side_twin28_*.txt
fi

if [ "$stage" = valid ]; then
  BODY=$ONE $PY score.py valid judged < /dev/null > $OUT/valid_one_eye.txt 2>&1
  cat $OUT/valid_one_eye.txt
  awk -v bar0=5.95 -v bar9=3.45 '/ brain: / {
    for (i = 1; i <= NF; i++) { if ($i ~ /^L[0-9]+$/) lv = substr($i, 2); if ($i == "seen") floor = $(i + 1); if ($i == "hits") hits = $(i + 1) }
    bar = lv == 0 ? bar0 : bar9
    print "one eye bar (PREREG, HB-391) L" lv ": hard hits " hits " = 0, floor " floor " >= " bar ": " ((hits + 0 == 0 && floor + 0 >= bar + 0) ? "PASS" : "FAIL")
  }' $OUT/valid_one_eye.txt | tee $OUT/valid_one_eye_bar.txt
fi
