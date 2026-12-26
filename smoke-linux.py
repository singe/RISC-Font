#!/usr/bin/env python3
"""Compiler-free verification of the shipped font, using stock FreeType only.

Expected screen pixels below are test fixtures, not computed by a shell emulator.
This script never builds or invokes the native reference executable.
"""
import os
import tempfile
from pathlib import Path
from render import Session
from verify import expected_pixels, visible

ROOT = Path(__file__).resolve().parent
FONT = ROOT / "RISC-Font-v07.ttf"

def main():
    os.chdir(ROOT)
    state = None
    count = 0

    def transact(command, expected=b"", payload=b"", screenshot=None):
        nonlocal state, count
        # Deliberately open a new FreeType face for every command.
        with Session(FONT) as font:
            image, pixels, elapsed, version, new_state = font.exchange(
                command, payload=payload, checkpoint=state
            )
        if pixels != expected_pixels(expected):
            raise RuntimeError(f"{command!r}: expected {expected!r}; got {visible(pixels)}")
        if new_state is None or len(new_state) != 2304:
            raise RuntimeError(f"{command!r}: invalid or missing checkpoint")
        state = new_state
        count += 1
        print(f"PASS {count:02d} {command:30s} {elapsed:7.2f} ms  FreeType {version}")
        if screenshot is not None:
            image.save(screenshot)

    transact("echo HELLO", b"HELLO\n")
    transact("run fib 8", b"0 1 1 2 3 5 8 13\n")
    transact("writeln a FIRST")
    transact("writeln a SECOND")
    transact("cat a", b"FIRST\nSECOND\n")
    transact("head -n 2 a | wc", b"2 2 13\n")
    transact("cat a | grep FIRST | wc", b"1 1 6\n", screenshot=ROOT/"smoke-output.png")
    transact("grep SECOND < a > b")
    transact("cat b", b"SECOND\n")
    transact("load", b"LOADED\n", payload=(ROOT/"utilities"/"grep.rfx").read_bytes())
    # The image and filesystem persist without sending payload again.
    transact("cat a | exec FIRST | wc", b"1 1 6\n")
    # Save to disk, then pass the identical raw bytes to a new face.
    with tempfile.TemporaryDirectory() as d:
        p = Path(d)/"session.bin"
        p.write_bytes(state)
        state = p.read_bytes()
        transact("cat b", b"SECOND\n")
    # Hinting disabled: screen becomes the unhinted outline, not guest output.
    with Session(FONT) as font:
        _, pixels, _, _ = font.draw("echo HI", hint=False)
    if len(pixels) != 4480 or not all(pixels):
        raise RuntimeError("unhinted control did not return the expected unprocessed outline")
    print("PASS unhinted control: guest output disappears when TT instructions are disabled")
    print(f"PASS: {count} transactions + unhinted control; no reference emulator invoked")
    print(f"Actual glyph bitmap: {ROOT/'smoke-output.png'}")

if __name__ == "__main__":
    main()
