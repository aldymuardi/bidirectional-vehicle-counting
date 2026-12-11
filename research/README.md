**Frozen research route**

The files in `frozen_runtime/` retain their original bytes and strict protocol hashes.
Video inputs, model weights, installed packages, FFmpeg and a virtual environment are not
included. Restore those separately before requesting a real inference run.

`run_controlled.py` runs one predeclared condition. `bootstrap_execution.py` is the original
full-batch orchestrator, retained for source study; it is not the public quick-start entry.
The packaged CLI lists conditions without importing a model, or delegates one selected
condition after input/source checks. Its `--check-only` route does not establish GPU execution.

The original source snapshot kept by GH.02 outside this public tree preserves the remaining
project scripts before import/path adaptation. Public mapping is recorded in
`provenance/source_to_public_map.csv`. Historical templates retain their original context;
current README/report status must not be inferred from an old generated report.
