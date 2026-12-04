# Operational change investigation

Decompose a change in revenue by segment and reconcile each contribution to the total change.

Original TrueState reference implementation under Apache-2.0. The bundled sample is synthetic; calculated sample results are not production performance claims.

## Run locally

Requires Python 3.12 or newer. No package installation, account, model API, GPU or network connection is required for the sample. Download/extract the complete package and open this directory.

```sh
python3 run.py --input sample.csv --output-dir output
python3 -m unittest -v test_run.py
```

To analyse your own data, supply another CSV with the documented columns:

```sh
python3 run.py --input /path/to/input.csv --output-dir /path/to/results
```

## Data contract

CSV columns: `period` (`prior` or `current`), `segment`, `revenue`, `units`. Revenue may be signed; units must be non-negative. Both periods must be present. Aggregate input rows at a consistent grain before supplying them.

## Outputs and evidence

- `analysis.json`: actual calculated metrics, findings and detailed values.
- `report.md`: readable findings and limitations.
- `provenance.json`: input, source and output SHA-256 hashes plus the actual run time.

Outputs remain on the machine where you run this command. No usage telemetry or customer data is uploaded. Source bytes are recorded independently of Git; no upstream repository commit is invented.

## Local service / container deployment

```sh
python3 serve.py
# Open http://127.0.0.1:8080/analysis.json or /report.md
python3 deploy.py              # prints the local deployment plan
python3 deploy.py --execute    # explicitly builds and runs the local container
```

`deploy.py --execute` streams only the manifest-listed source files to Docker; local output directories and other private files are excluded from its build context. The helper uses Docker already installed on your machine.

`serve.py` calculates the selected CSV once at startup and serves allowlisted outputs only. It provides `/health` and honours `PORT`, `SOLUTION_INPUT`, `SOLUTION_OUTPUT` and `SOLUTION_HOST`. The default listener is loopback; the Docker image explicitly binds its container interface. The container runs as a non-root user with read-only application files.

Managed cloud deployment is assisted. An operator can deploy this HTTP container behind authenticated infrastructure after reviewing data, access and costs. No live cloud deployment, load qualification or signed distribution is claimed here. Do not bake customer data into an image or expose private reports publicly. Pin the base image digest for a production deployment.

## Method and limitations

The comparison is descriptive. Period, segment and currency definitions are user-supplied. No causal impact, significance or experimental attribution is claimed.

## Adapt and contribute

Change the method or configuration, add a known-answer test, run the tests and retain source/input/output receipts. Contributions should preserve the original solution ID and record upstream repository/commit identity when actually available. Publish only deliberately selected source and synthetic fixtures; private data and credentials are not part of the package.
