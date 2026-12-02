#!/bin/sh
# Runs every suite. Builds the JSFX host first if it is not there.
set -e
cd "$(dirname "$0")/.."
[ -x tools/host/bin/jsfxhost ] || tools/host/build.sh
python3 -c "import numpy" 2>/dev/null || { echo "needs numpy: pip install numpy"; exit 1; }

fail=0
for suite in tests/test_sound.py tests/test_rules.py tests/test_window.py; do
  printf '%-22s ' "$(basename "$suite")"
  if ! python3 "$suite"; then fail=1; fi
done
exit $fail
