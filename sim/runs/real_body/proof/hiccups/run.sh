set -u
cd "$(dirname "$0")"
PY=${PY:-../../../../.venv/Scripts/python.exe}
{
  $PY hiccups.py --minutes 60 --loss 0.02 --delay 50 < /dev/null
  $PY hiccups.py --minutes 60 --loss 0.1 --delay 50 < /dev/null
  for ms in 100 160 250; do $PY hiccups.py --minutes 10 --loss 0.02 --delay $ms < /dev/null; done
} 2>&1 | tee hiccups.txt
