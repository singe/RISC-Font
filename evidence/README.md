# Execution evidence and test outputs

The `v1.0/` directory contains the **original result JSON, benchmark logs,
browser/CLI logs and compiler identification** recovered from the v1.0 release
archive. These are release-time observations, not new test runs. The
original binaries and all original files/paths are preserved exactly in
the `v1.0` tag.

Historical images were shipped with v0.1–v0.9. Retrieve an image or the
complete original release directly from its tag, for example:

```sh
git show v0.6:execution-evidence.png > /tmp/risc-v06-evidence.png
git archive --format=zip --prefix=RISC-Font-v0.6/ v0.6 > /tmp/RISC-Font-v0.6.zip
```

Fresh local tests generate root-level JSON/logs and other transient
outputs. These are ignored to avoid overwriting the archival evidence.
See [repository guide](../docs/REPOSITORY.md) for the test commands.
