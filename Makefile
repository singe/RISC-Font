# Convenience targets for the current main branch. Historical tags retain
# their original commands and release layout.
.DEFAULT_GOAL := help
PYTHON ?= python3
HOST_CC ?= cc
HOST_CFLAGS ?= -O2 -Wall
NODE ?= node

.PHONY: help reference-build smoke verify continuation wasm-compare test-full history web-page rebuild wasm

help:
	@printf '%s\n' 'RISC.ttf research project' \
	  '  make smoke          Run continuation and WASM/native checks on prebuilt artifacts' \
	  '  make verify         Run the released shell/pixel/budget regression suite' \
	  '  make test-full      Run all v1.0 suites (Clang/LLD for RV32I required)' \
	  '  make history        Verify all recovered tagged trees against provenance' \
	  '  make web-page       Re-embed the checked-in font, WASM and RFX4 payloads' \
	  '  make rebuild        Recompile firmware/ROM and regenerate font and web page' \
	  '  make wasm           Rebuild FreeType WASM (requires documented WASI setup)'

reference: reference.c mini-rv32ima.h
	$(HOST_CC) $(HOST_CFLAGS) reference.c -o $@

reference-build: reference

verify: reference
	$(PYTHON) verify.py --existing-font

continuation: reference
	$(PYTHON) continuation_tests.py

wasm-compare:
	$(NODE) web/test_wasm.cjs > wasm-results.json
	$(PYTHON) web/compare_wasm.py

# No guest cross-compiler needed: these use the checked-in RFX4 images/font.
smoke: continuation wasm-compare

# Remaining suites create new RV32I binaries and repack ROMs.
test-full: verify smoke
	$(PYTHON) isa_tests.py
	$(PYTHON) runtime_tests.py
	$(PYTHON) repack_test.py
	$(PYTHON) fs_tests.py
	$(PYTHON) session_tests.py
	$(PYTHON) pipe_tests.py
	$(PYTHON) catalogue_tests.py
	$(PYTHON) script_tests.py
	$(PYTHON) bench.py

history:
	$(PYTHON) scripts/verify_history.py

web-page:
	$(PYTHON) web/build_web.py

rebuild:
	./build_guest.sh
	$(PYTHON) build_font.py
	$(PYTHON) web/build_web.py

wasm:
	./web/build_freetype_wasm.sh
	$(PYTHON) web/build_web.py
