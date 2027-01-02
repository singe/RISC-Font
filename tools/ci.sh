#!/usr/bin/env bash
# Run one suite from a disposable repository root.
set -euo pipefail
cd "$(dirname "$0")/.."
unset RISC_RESULTS
case "$1" in
  build)
    sh examples/input/build.sh
    cmp results/input-build/ask.rfx examples/input/ask.rfx
    cmp results/input-build/ask.txt examples/input/ask.txt
    python3 tools/check_docs.py
    manual=$(mktemp --suffix=.html)
    trap 'rm -f "$manual"' EXIT
    python3 tools/build_manual.py "$manual" --pages-ref "$(git rev-parse HEAD)"
    python3 tools/check_pages.py "$manual"
    python3 font/build.py
    (cd copy && sha256sum -c SHA256SUMS)
    python3 neon/build.py
    python3 neon/verify.py
    python3 tests/journal/report.py
    (cd carbon && python3 page.py && sha256sum -c evidence/SHA256SUMS)
    git diff --exit-code -- copy/RISCFont-v1.51.ttf copy/Prompts.txt copy/Import.txt copy/Pipeline.txt copy/banks.json copy/pool.json neon/Carbon-Copy-Neon.html
    for test in examples/*/verify.py; do python3 "$test"; done
    ;;
  legacy)
    make smoke
    make verify
    make history
    ;;
  qt)
    python3 examples/input/repaint.py
    for test in tests/journal/test_guide.py examples/{compiler,kindling,multi-stage,pipeline-stage,stream-copy}/test_edges.py; do
      copy/with-font /usr/bin/python3 "$test"
    done
    sh examples/bridge/groundhog.sh qt
    ;;
  multi-stage)
    sh examples/hair-trigger/check.sh
    sh examples/input/check.sh
    sh examples/fine/check.sh
    sh examples/kindling/check.sh
    sh examples/multi-stage/check.sh
    ;;
  compiler)
    sh examples/scriptorium/check.sh
    # An empty run must never borrow the released sheet.
    empty=$(python3 carbon/run_results.py compiler)
    if RISC_RESULTS="$empty" copy/with-font /usr/bin/python3 examples/compiler/test_restart.py qt read >"$empty/read.log" 2>&1; then
      echo "Read unexpectedly succeeded before write" >&2
      exit 1
    fi
    if ! grep -F "FileNotFoundError" "$empty/read.log" | grep -F "$empty/qt/Compiler.txt" >/dev/null; then
      cat "$empty/read.log" >&2
      exit 1
    fi
    echo "PASS read requires a write in the same run"
    sh examples/compiler/check.sh
    sh examples/bridge/check.sh
    sh examples/bridge/groundhog.sh chromium
    ;;
  baseline) tests/carbon/benchmark baseline ;;
  carbon) tests/carbon/verify.sh ;;
  full)
    mkdir -p results
    for src in examples/*/*.c; do
      python3 tools/rfxpack.py --source "$src" --output "results/$(basename "$src" .c).rfx"
    done
    make test-full
    ;;
  neon)
    RISC_RESULTS=$(python3 carbon/run_results.py neon)
    export RISC_RESULTS
    cd neon
    python3 build.py
    python3 guide_test.py
    for engine in chromium firefox webkit; do
      ENGINE="$engine" python3 test.py write read audit demo
      ENGINE="$engine" python3 ui_test.py
    done
    for test in mobile_test catalog_test control architecture_test verify; do python3 "$test.py"; done
    ;;
  *) sh "examples/$1/check.sh" ;;
esac
