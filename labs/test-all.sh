#!/usr/bin/env bash
# Runs every lab end to end: setup, check (must fail), solution, check (must pass), cleanup.
# Usage: ./test-all.sh            all labs
#        ./test-all.sh 02 05      just these
# Takes about 30 minutes for all of them. Lab 02 is checked in both parts.
set -uo pipefail
cd "$(dirname "$0")" || exit 1
labs=("$@")
[ ${#labs[@]} -eq 0 ] && labs=(01 02 03 04 05 06 07 08 09 10 11 12 13 14 15 16 17)
results=()
for n in "${labs[@]}"; do
  dir=$(ls -d "${n}"-*/ | head -n1); dir=${dir%/}
  echo "=== $dir"
  status=PASS
  parts=(""); [ "$n" = "02" ] && parts=("space" "inodes")
  for part in "${parts[@]}"; do
    "./$dir/setup.sh" $part >/dev/null || { status="FAIL (setup $part)"; break; }
    sleep 30   # let the symptoms show up
    if "./$dir/check.sh" >/dev/null 2>&1; then status="FAIL (check passed while broken $part)"; break; fi
    "./$dir/solution.sh" >/dev/null 2>&1 || { status="FAIL (solution $part)"; break; }
    sleep 10
    "./$dir/check.sh" >/dev/null 2>&1 || { status="FAIL (check after solution $part)"; break; }
  done
  "./$dir/cleanup.sh" >/dev/null 2>&1 || true
  echo "$dir: $status"
  results+=("$dir: $status")
done
echo
printf '%s\n' "${results[@]}"
! printf '%s\n' "${results[@]}" | grep -q FAIL
