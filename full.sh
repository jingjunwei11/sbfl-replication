#!/bin/sh
set -eu
cd "$(dirname "$0")"
PY=${PYTHON:-python3}
"$PY" -c 'import sys; assert sys.version_info >= (3,10)'
mkdir -p raw
case "${1:-all}" in
all|lang)
  cp active-bugs.csv raw/
  (
    cd raw
    while read -r lib; do
      test -f "${lib##*/}" || curl -fsSL --retry 4 --retry-all-errors "https://repo.maven.apache.org/maven2/$lib" -o "${lib##*/}"
    done < ../deps
    "$PY" ../getlang.py
  )
  "$PY" lang.py raw $(tail -n +2 active-bugs.csv | cut -d, -f1)
  "$PY" pack.py raw lang ;;
c) ;;
*) echo 'Usage: sh full.sh [lang|c|all]'; exit 1 ;;
esac
if test "${1:-all}" != lang; then
  test -f raw/cf.tgz || curl -fsSL --retry 4 --retry-all-errors https://www.comp.nus.edu.sg/~release/codeflaws/codeflaws.tar.gz -o raw/cf.tgz
  "$PY" -c 'import hashlib; assert hashlib.sha256(open("raw/cf.tgz","rb").read()).hexdigest()=="2673fc16fa05590c5c1171f5b633594713ae9207346a3d0ba4c4d8b2eea82b11"'
  "$PY" extract.py
  if test -z "${CF_IMAGE:-}"; then docker build -t sbfl-c:12 - < Dockerfile; fi
  COPYFILE_DISABLE=1 tar cf - -C raw cf -C "$PWD" codeflaws.py delta.py common.py | docker run --rm -i --network none --cap-drop ALL --security-opt no-new-privileges --read-only --tmpfs /tmp:exec,size=384m --cpus=3 --memory 1g --pids-limit 100 -u 65534:65534 --entrypoint sh "${CF_IMAGE:-sbfl-c:12}" -c 'cd /tmp && tar xf - && python3 -B codeflaws.py' >raw/cf.jsonl
  "$PY" pack.py raw c
fi
"$PY" run.py
