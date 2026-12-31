#!/bin/sh
# Runs every suite, side by side. Builds the JSFX host first if it is not there.
set -e
cd "$(dirname "$0")/.."
[ -x tools/host/bin/jsfxhost ] || tools/host/build.sh
python3 -c "import numpy" 2>/dev/null || { echo "needs numpy: pip install numpy"; exit 1; }

out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
suites="test_sound.py test_shape.py test_rules.py test_window.py"
for suite in $suites; do
  ( if python3 "tests/$suite" > "$out/$suite" 2>&1; then echo 0; else echo 1; fi > "$out/$suite.code" ) &
done
wait
fail=0
for suite in $suites; do
  printf '%-22s ' "$suite"
  cat "$out/$suite"
  [ "$(cat "$out/$suite.code")" = 0 ] || fail=1
done
exit $fail
