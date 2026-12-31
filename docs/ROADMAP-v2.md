> Historical roadmap. Use tag `v1.35-long-division` for the source paths cited below. See the [maintainer guide](maintenance.md) for current builds.

# RISC-Font roadmap to v2.0
**28 December 2026 · Baseline v1.34 Filing Cabinet · Git 8c6f607**

## The Personal Computer

The v2.0 test is whether someone can **write a program, use it on real data, close the document, and come back to their work**. The RISC-V processor, shell, programs, scheduling and filesystem must operate inside the TrueType font. The revised Personal Computer goal supersedes the early Linux and BusyBox boot idea. Keep kernel boot as a separate research project.

**Next release — v1.35 Long Division.** Close the gap between what the disk can hold and what a program can process. Then make files survive a restart before tackling session recycling. Interactive input unlocks editing, and editing makes scripts useful. Independent C programs and a clean installation prove the machine is usable outside its development environment.

## What changed

| Earlier plan | Delivered or rescheduled | Evidence and remaining gap |
|---|---|---|
| v1.29 Common Language | v1.29 and v1.29.1 Toolchain | A shared pipeline interface and a verified Clang build through Zig allow freestanding C stages such as `cut`. Programs are packed at build time. |
| v1.30 Toolbox | v1.30 Utilities | 20 additional C commands. Some classic commands still use a separate parser and have different limits. |
| v1.31 Long Division | Moved to v1.35 | Larger programs and files arrived first. End-to-end 8 KiB streaming remains open. |
| Additional memory work | v1.31 Extended Memory, v1.32 Paging, v1.33 Virtual Memory | Executable pages and a three-page C filter work. This solves code placement. File access and pipe capacity have separate limits. |
| v1.32 Filing Cabinet | v1.34 Filing Cabinet | 352 dynamically allocated 192-byte blocks, 67,584 usable bytes, 32 files, 8,192 bytes per file, rollback and `fsck`. The volume lasts for one renderer session. |
| v1.33–v1.39 | Proposed v1.36–v1.42 | Retain the seven remaining milestones in their original order. The new numbers and acceptance tests below are planning proposals. |

The v1.34 tag is the last recovered source checkpoint. The previous chat reported a reduction from 113 to 98 slices and a successful `fsck` during v1.35 development. A long single line still triggered a FreeType error. No corresponding patch or release was recovered. Treat those observations as debugging clues. Reproduce the failure and measure again.

## v1.35 · Long Division

**Release demonstration**

```sh
cat big | lower | grep hello > result;
```

Use an 8,192-byte mixed-case fixture with matches near the beginning, across boundaries and at the end. Make the expected result larger than 1,524 bytes so the test exercises both reading and writing. The semicolon submits the command.

1. **Establish the baseline.** Start from `v1.34-filing-cabinet`. Capture the four existing suites and same-machine timing. Save the input and independent Unix reference output. Confirm the old guest path rejects the large file.
2. **Fix the entire data path.** Trace the 1,524-byte guest window, per-link totals and output limit separately. Stream through bounded buffers using offsets into allocated blocks. Preserve backpressure and state across pauses. Do not introduce a special case for this command.
3. **Make forward progress measurable.** The current job budget is 27 slices. Measure RV32I work, disk accesses and renderer failures separately. Resume long jobs in bounded chunks. Check that a redraw never reruns a committed write. A low slice count alone cannot establish correctness.
4. **Prove the bytes.** Compare the entire destination with a C-locale reference using `tr 'A-Z' 'a-z'` and `grep hello`. Verify status, input preservation, allocation, replay and `fsck`. Test 1,524 and 1,525 bytes, 8,191 and 8,192 bytes, split matches at pipe and disk boundaries, no matches, all matches, one long line and a missing final newline. Document any departure from Unix semantics.
5. **Test failure and recovery.** Exercise output above 8,192 bytes, a nearly full disk and fragmented free space. Require an explicit error, a consistent volume and a usable next prompt. Define the fate of an existing destination before running failure tests. Prefer preserving it on allocation failure.
6. **Publish the scope honestly.** Record which stages accept full-size streams, which still buffer lines, and which retain older limits. Run the release checks below and ship the matching demo, TTF, evidence and bundle.

## From a session to a computer

| Proposed release | Build | Proof required before moving on |
|---|---|---|
| **v1.36 Carbon Paper** | Save a versioned filesystem checkpoint in document text. Define encoding, size, integrity checks and restore semantics. | Save a fragmented volume, close the renderer, reopen in a fresh process and compare every name, length and byte. Test a full disk. Reject damaged or truncated checkpoints without damaging live files. Restore without replaying the original commands. |
| **v1.37 Groundhog Day** | Recycle the finite command sheet using checkpoints. Define what happens to history, live jobs and drafts. | Run 1,000 short submissions across repeated rollovers of the current 101-slot sheet. Append numbered records, repaint old rows, then reopen. Show no missing or duplicate records, bounded state and stable typing. |
| **v1.38 Awaiting Input** | Allow a foreground program to suspend on stdin and resume on a later submission. Separate data from shell commands. | A program accepts two lines, waits without spinning, handles EOF and can be cancelled. Repainting does not feed it a line twice. The next shell command works. |
| **v1.39 Fine Editor** | Build a small line editor on the interactive path. Include print, insert, replace, delete, write and quit. | Edit a multiline file, discard one change, save another and reopen. Compare exact bytes. Test a failed save to a full disk. |
| **v1.40 Scriptorium** | Execute saved scripts with arguments, variables, integer arithmetic, conditions and loops. Specify limits and interruption. | Author a script in the editor, pass it a filename, branch on command status, loop over input and redirect a report. Interrupt a runaway loop and recover the prompt. Repeat after reopening. |
| **v1.41 Port Authority** | Document the guest C interface, compiler, packaging, resource limits and error handling. Test independent authorship. | Give another developer the SDK and a new utility brief. Build their source through the documented path, run it in a pipeline and compare bytes and status with a native reference. Record whether repacking the font was required. |
| **v1.42 Boot Camp** | Automate installation and startup. Publish a compatibility matrix and a reproducible release kit. | On a clean system, start a supported native editor, run the offline HTML independently, reopen a checkpoint and reproduce the demonstration. Explain how unsupported hinting or rendering settings fail. |

**Port Authority stretch test.** Freeze the TTF hash before an independent developer chooses the utility. Load and execute their compiled program as data with the same font. This stronger claim requires a program loader. A successful rebuild with a new embedded program proves portability of the SDK only. Decide whether to require the frozen-font test before designing the checkpoint format.

## v2.0 · Release demonstration

Use one continuous session and a fresh restart. The steps below describe behaviour. Future command syntax remains open.

1. Start from the published kit. Create or import the known 8 KiB fixture and run the Long Division pipeline.
2. Write a script in the guest editor. Accept input, process the saved result with an independently authored utility and write a report.
3. Cross a sheet rollover while appending a numbered record. Save the document and terminate the renderer.
4. Reopen in a clean process. Verify the script, report, record count and file contents. Run the script again with different input and check the new output and disk integrity.
5. Give the kit to someone else to reproduce. Publish the supported environments, timings, exact outputs, known limits and the hash of the font used.

**Host boundary.** The editor may deliver text, save the document and render glyphs. The HTML may host FreeType and display its outlines. External tools may compile code and check results. The font owns command execution, guest state, file interpretation and checkpoint semantics. Record any host assistance explicitly. Demonstrate the native path separately so a browser-only success cannot conceal a dependency on JavaScript.

## Release checks for every milestone

| Regression suite | Saved v1.34 baseline |
|---|---:|
| Original commands | 100/100, 173 output rows |
| Unix compatibility | 44/44, including exit status |
| Mixed pipelines | 296/296 |
| Filesystem | 137/137 commands across four scenarios |

Keep the **79 utility checks** as additional coverage, alongside paging, integrity, replay, overflow, native Qt and browser checks. Add a permanent regression for each milestone. The figures above come from saved evidence. No new suite run was performed for this roadmap.

### Typing and execution

Use the earlier **median ordinary-key latency below 20 ms** criterion on each workload, including the new one. Publish three runs, p95, the count of keys taking at least 20 ms, submission time and long-job completion time separately. Measure during a running job once concurrent input is supported. Keep p95 below 20 ms as a proposed improvement. The present evidence cannot support a claim that every key finishes within 20 ms.

| Saved v1.34 native Qt workload | Median key, ms | p95 key, ms | Median submit, ms |
|---|---:|---:|---:|
| Standard | 7.94 | 15.12 | 104.19 |
| File | 12.54 | 24.69 | 209.43 |
| Paged utility | 12.85 | 26.27 | 234.87 |
| Completely full volume, first trial | 15.64 | 28.07 | 145.71 |

These offscreen Qt measurements cover event delivery and processing. They exclude physical display latency and separate the submitting semicolon from ordinary typing. The file workload predates the proposed 8 KiB pipeline.

### Handoff

Commit a recoverable development checkpoint after each working increment. For a release, tag the tested commit and publish a complete Git bundle, source ZIP, TTF, standalone HTML, prompt sheet and results archive. Verify the bundle in a fresh clone and compare the demo and font hashes. Include a short note with the last passing command, unresolved failures and the next experiment.

### Evidence map

The release sequence and future milestone names come from *Explaining Shellvetica*, 28 December 2026. For implementation details at Git tag `v1.34-filing-cabinet`, start with these repository paths.

- `README.md`, `toolchain/README.md`, `vm/README.md` — version history, C compilation and executable paging.
- `cabinet/README.md`, `cabinet/disk.py`, `cabinet/streams.S`, `cabinet/scheduler.S` — storage, streaming limits and execution budgets.
- `cabinet/evidence/regressions.log`, `filesystem.json`, `utilities.json` and `timings.md` in the same evidence directory — saved tests and timing data.
