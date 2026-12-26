# Equity Research Lab

A public, reproducible software testbed for equity research methodologies. This is independent of any private strategy repository. It is a testing and publication project, not a general-purpose hosted compute service.

## Run

```sh
python3 -m unittest -v
python3 experiment.py --case lagged --output results/lagged.json
```

Open **Actions → Research verification → Run workflow** for eight independent, small reproducibility checks. The matrix has a maximum of eight simultaneous jobs and the workflow shares one repository-wide concurrency group, so overlapping invocations cannot increase that cap. The jobs have a ten-minute timeout and only read the repository. Every job writes a JSON artifact with the hypothesis, synthetic input hash, measured outcome, expected outcome, elapsed time and pass/fail; failure artifacts are retained as well. The default checks are short enough to run locally, too.

### Data and research controls

- Only original code, synthetic fixtures and material explicitly cleared for public redistribution. Never add private strategy code, vendor data, credentials, personal data, or sealed evaluation data.
- Register a testable hypothesis and a small bounded job before dispatch; no arbitrary shell commands, open-ended sweeps or scheduled compute.
- Compare causal timing, transaction costs, missing-data handling, numerical stability and metrics to independent calculations. Synthetic tests are engineering evidence, **not** market alpha.
- Record failures and reusable methods separately; don't discard negative results. Any future historical reproduction needs separately reviewed provenance, dates, permissions, benchmarks, and a fixed stopping rule.
- Use Actions only to test, reproduce and publish this project's software and research artifacts, consistent with [GitHub's Actions terms](https://docs.github.com/en/site-policy/github-terms/github-terms-for-additional-products-and-features#actions). Profile locally and use dedicated research compute for sustained workloads.
- No live trading or broker connectivity.
