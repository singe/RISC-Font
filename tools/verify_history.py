#!/usr/bin/env python3
"""Verify recovered release trees using the recorded SHA-256 of every file."""
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "docs/release-provenance.json"
EDITOR = ROOT / "docs/editor-provenance.json"


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def main():
    manifest = json.loads(MANIFEST.read_text())
    manifest["releases"].extend(json.loads(EDITOR.read_text())["releases"])
    count = 0
    for release in manifest["releases"]:
        tag = release["tag"]
        commit = git("rev-parse", tag + "^{commit}").decode().strip()
        if commit != release["commit"]:
            raise SystemExit(f"{tag}: tag resolves to a different commit")
        # -z protects names containing whitespace. The historical releases
        # use plain paths, but there is no need to rely on that.
        records = git("ls-tree", "-rz", tag).split(b"\0")
        files = {}
        for record in filter(None, records):
            meta, path = record.split(b"\t", 1)
            mode, kind, obj = meta.decode().split()
            if kind != "blob":
                raise SystemExit(f"{tag}: unexpected non-blob object {path!r}")
            data = git("cat-file", "blob", obj)
            files[path.decode()] = {
                "size": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
                "executable": mode == "100755",
            }
        if files != release["files"]:
            differences = sorted(
                path for path in set(files) | set(release["files"])
                if files.get(path) != release["files"].get(path)
            )
            raise SystemExit(f"{tag}: mismatches: {differences}")
        count += len(files)
        print(f"PASS {tag}: {len(files):3} files ({commit[:12]})")
    print(f"PASS {len(manifest['releases'])} tags; {count} file/hash/mode checks")


if __name__ == "__main__":
    main()
