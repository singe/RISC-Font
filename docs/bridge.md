# Groundhog Day · sheet rollover and Carbon Bridge

[Manual](README.md) · [First session](getting-started.md) · [Filesystem](filesystem.md) · [Tests](testing.md)

## Recycle a sheet in v1.47

1. Finish or discard any unsubmitted text. Save at a semicolon boundary under a unique name. Leave room to finish a job or upload before the 101 ordinary slots run out. Each 29 characters or part thereof costs a slot.
2. Type `roll;` at an idle prompt. It works early and in the extra slot 102. The **Groundhog Day** example in Neon starts with `appendln a AA;appendln a AB;appendln a AC;`.
3. Transcribe the displayed rows exactly, including semicolons, followed by `restore;`. Use a blank sheet in a **fresh process** with RISCFont-v1.48.1.ttf. Omit line breaks. For the three records above, the entire input is

```text
~KAwR_KcUSYwCJAQAAAAAhBAAAAAA;~DA4_BFkCAEAAAAAAAAAAAAAAAAAA;restore;
```

4. Expect `RESTORED`. Run `cat a;fsck;` for AA, AB, AC and OK. Save under a **new name**, close the process and verify the saved file again before retiring the predecessor. Try `appendln a AD;cat a;`. Only the new sheet acquires AD.
5. If a save is interrupted or the successor fails verification, discard that copy and retry from the last good file. Undo applies to the editable draft. To undo completed work, reopen an earlier save in another process. History and undo do not cross sheets. An incomplete draft is never a rollover request.

If a batch is waiting, finish with `resume;` or use `cancel;`. Commit or abort an unfinished upload. If the reserved slot receives an ordinary command, it has no guest effect. Reopen the previous save or remove that last command from a **copy** of the UTF-8 source and reopen it in a fresh process. Preserve all markers. If the font reports `TOO LARGE - KEEP OLD SHEET`, the disk remains in the original journal. Keep that journal. Compact or remove unneeded files only on a separate working copy with enough slots left.

## Carbon Bridge compatibility

**v1.46** lets you rebuild a disk in a new process without the commands that created it. The old sheet can stay closed. A checkpoint holds a logical disk image and subsequent commands form a new journal. The original journal remains the best way to keep a large, poorly compressible disk.

## Try a prepared disk

In offline Neon, select **Carbon Bridge**. In Qt, open [Bridge.txt](../examples/bridge/fixtures/Bridge.txt) with [RISCFont-v1.48.1.ttf](../copy/RISCFont-v1.48.1.ttf). The first response should be `RESTORED`. Type the following commands, each including its final semicolon.

```text
cat a;
cat /bin/a;
/bin/a.out;
status;
fsck;
```

Expect `Root`, `Hi`, `hello`, `7` and `OK`. Open Source in Neon. The sheet starts with transfer rows and contains no compiler invocation. Try `echo More >> a;`, save, close the process and reopen the saved text. Run `cat a;` to see both lines.

## Transfer your own disk

1. On a fresh sheet, enter `echo Hi > a;snap;`. Leave this window open or save its text as a fallback.
2. The result is a picture. Transcribe the displayed rows beginning with `~`, including each semicolon. Finish with `restore;`. Use the same case and omit line breaks. Copying the original document copies the commands that made the picture.
3. In a **new process** with the same font, put this one line into a blank sheet. This example is the transfer for the single file above.

```text
~IAgR5mWUyqWbDAQAAAAAhBAAAAAA;~IlmCAAAAAAAAAAAAAAAAAAAAAAAA;restore;
```

4. Check for `RESTORED`, then run `cat a;fsck;`. Save this new document. The next open replays only its transfer rows and any subsequent commands.

A font can draw output but cannot place it on the clipboard or rewrite the editor buffer. The automated test reads the same visible pixels. No OCR or checkpoint decoder ships in either editor. Only open trusted sheets. The checksum detects mistakes and provides no authentication.

## What survives

| Carried over | Starts fresh |
|---|---|
| File bytes through logical EOF, names, directory links, record slots, file lengths and execute bits | Current directory (root), PATH, variables, status, scrollback, named RAM images and jobs |
| Empty files, directories, duplicate names under distinct parents, binary executables | Physical block placement, free list order, unused bytes and deleted data |

Run `snap;` at an idle prompt. Complete or cancel outstanding work first. A transfer row occupies one input slot. The final `restore;` uses one more. At least 53 ordinary slots remain, plus the dedicated rollover slot. The editor never rewrites a sheet automatically.

| Response | What to do |
|---|---|
| `DATA` | One transfer row was recorded. Continue through the final `restore;`. |
| `BAD SNAPSHOT` | Use a new blank sheet, verify every row and retry. Earlier ordinary commands invalidate the transfer prefix. Validation precedes disk writes. |
| `SNAP TOO LARGE` | Save the original journal. The font emits no partial image. Reduce the data on a separate copy if appropriate. |
| `RESTORED` | Check files and run `fsck;`. A healthy allocation map alone cannot prove contents. |

## Format and limits

[bridge.py](../kernel/bridge.py) generates TrueType functions 245–261. The editor recognises ordinary text only. The existing command reader gathers input, and the shared response path commits a visible result once. The CPU continuation frame serves as temporary storage while the guest is idle. Each of the next 32 continuation glyphs processes one directory slot. The disk geometry and parent and permission tables come from the existing kernel.

* Each row has a tilde and 28 characters from the Base64url alphabet followed by a semicolon. Four characters encode one 24-bit word, least significant six bits first. This differs from a standard Base64 byte stream.
* The 48-row display leaves 47 data rows plus the restore command. **329 words** include the three-word header and four words per occupied record. A single ordinary incompressible file fits at most 966 bytes before escape overhead. A disk full of repeated data can fit. There is no general 67,584-byte transfer guarantee.
* `roll;` uses 0x470000 plus the word count. It extends the original run format with tokens 0xff8000 + count followed by an initial word and a constant difference. Emit count words, adding the difference modulo 2²⁴ each time. A partial final triple remains literal or an ordinary run. This helps structured data such as consecutive records. The original 47-row ceiling still applies. Both versions share checksum, validation and publication routines. Older fonts cannot load the new version.
* For `snap;`, word zero is 0x460000 plus the unpadded word count. The next two words contain running sums modulo 2²⁴. Start A at word zero and B at one. For each subsequent payload word v, set A to A + v + 1, then B to B + A. Pad only the final row with zero words.
* A record starts with 14 length bits, directory and execute bits, a seven-bit one-based slot and a high bit for reuse of the previous payload. Word two holds the parent slot and seventh name byte. The following two words hold the first six name bytes in little-endian order.
* Pack file bytes three per word. A word starting with FE encodes a repeated byte in its low byte and a repetition count minus one in the middle byte, measured in triples. FF introduces a 16-bit count and a literal word. Escape reserved literals using a run of one. Mask unused tail bytes. Consecutive equal payloads can share encoded data. On restore each file receives independent blocks.
* The decoder checks framing, sums, padding, names, sibling uniqueness, ordered record IDs, parent chains, run lengths, sizes and allocation limits before loading. A damaged or partial text transfer must never be used as a substitute for the original.

The [Carbon Paper prototype](../carbon/README.md) keeps its own format and reader for older experiments. Its host moves outline symbols. Carbon Bridge works through the existing journal and display, carries path and execution metadata and does not accept .rfcp.txt as input.
