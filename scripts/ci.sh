#!/usr/bin/env bash
# Run one suite from a disposable repository root.
set -euo pipefail
case "$1" in
  build)
    python3 scripts/check_docs.py
    manual=$(mktemp --suffix=.html)
    trap 'rm -f "$manual"' EXIT
    python3 scripts/build_manual.py "$manual" --pages-ref "$(git rev-parse HEAD)"
    python3 scripts/check_pages.py "$manual"
    python3 copy/build.py
    (cd copy && sha256sum -c SHA256SUMS)
    python3 neon/build.py
    python3 neon/verify.py
    git diff --exit-code -- copy/Copy145.ttf copy/Prompts.txt copy/Import.txt copy/Pipeline.txt copy/banks.json copy/pool.json neon/Carbon-Copy-Neon.html
    for test in examples/*/verify.py; do python3 "$test"; done
    ;;
  legacy)
    make smoke
    make verify
    make history
    ;;
  qt)
    for test in copy/test_guide.py examples/{compiler,multi-stage,pipeline-stage,stream-copy}/test_edges.py; do
      copy/with-font /usr/bin/python3 "$test"
    done
    ;;
  baseline) carbon/benchmark baseline ;;
  carbon) carbon/verify.sh ;;
  full)
    mkdir -p results
    for src in examples/*/*.c; do
      python3 rfxpack.py --source "$src" --output "results/$(basename "$src" .c).rfx"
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
