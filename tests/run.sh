#!/bin/bash
# Builds the add-on and tries it in real Firefox, 3 browsers at a time (about a minute).
#   tests/run.sh [group ...]                all groups, on a local stand-in for YouTube
#   SITE=youtube tests/run.sh [group ...]   on YouTube itself, one browser at a time. Use it rarely:
#                                           after many visits Google asks for a robot check.
# Set SHOTS=<folder> for screenshots.
cd "$(dirname "$0")/.." || exit 1
E=~/.cache/fd-e2e
export LD_LIBRARY_PATH=$E/libs/usr/lib64:$E/firefox FONTCONFIG_FILE=$E/fonts.conf PYTHONWARNINGS=ignore PYTHONDONTWRITEBYTECODE=1
python3 build.py && node tests/patterns.test.js || exit 1
ALL="carry settings pages player keys autoplay switch narrow"; JOBS=3
[ "$SITE" = youtube ] && ALL="${ALL/pages /} carry_browse" JOBS=1   # "pages" needs the stand-in's addresses
[ $# -eq 0 ] && set -- $ALL
printf '%s\n' "$@" | xargs -P $JOBS -I{} sh -c 'out=$(timeout 100 '"$E"'/venv/bin/python tests/test_firefox.py {} 2>&1); rc=$?; printf "== {}\n%s\n" "$out"; exit $rc' \
  && echo "ALL PASSED" || { echo "SOME FAILED"; exit 1; }
