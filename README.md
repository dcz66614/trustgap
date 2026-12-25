# P078 TrustGap

Open VSX Workspace Trust declaration-gap measurement + `trust-gap` triage CLI.

**Headline:** 87.0% (95% CI 82.9–91.1%, frame-weighted) of code-bearing,
non-deprecated extensions among the top-15,000 Open VSX extensions declare
no `capabilities.untrustedWorkspaces` support in their latest manifest.
Undeclared extensions are disabled by default in VS Code Restricted Mode;
this measures a declaration/availability gap, not insecurity.

P078 supersedes the original ComplexityTransfer registration (2026-11-29,
NO-GO; old Drive folder left untouched).

## CLI

```sh
PYTHONPATH=src python3 -m trust_gap ms-python/python
PYTHONPATH=src python3 -m trust_gap namespace/name --version 1.2.3 --json
# or: pip install . && trust-gap namespace/name
```

Exit 1 iff truly unresolved (code-bearing, not deprecated, no valid
declaration; `supported: false` counts as declared), 2 on fetch/parse
failure (404, 429, malformed manifest, `--version` not returned verbatim),
0 otherwise (declared, codeless, deprecated).

## Layout

- `paper/` — paper.tex/pdf (pdflatex, 5 pages, 2 figures), figures/
- `results/summary.json` — single source for every number
- `RESULTS_SUMMARY.md`, `SPEC_FREEZE.md`, `research/NOVELTY_REVIEW.md`,
  `UNIT_TEST_REPORT.md`
- `src/trust_gap/` — core.py (classifier), fetch.py (Open VSX latest
  resolution), cli.py
- `data/` — frame.json, pilot/main samples + SHA-256 snapshots,
  sensitivity.json, audit cases + manual notes
- `scripts/` — fetch_frame, sample_fetch, analyze, sensitivity,
  audit_draw, build_figures, verify_all, package_release
- `tests/` — classifier/CLI/fetch boundary tests + sensitivity filter tests
- `handoff/final-review-r1/ + final-review-r2/` — final-review brief + 10 attachments
- `release/P078_RELEASE.zip` — deterministic release (two builds identical)

## Reproduce offline

```sh
python3 scripts/verify_all.py   # fail-closed: reclassification, closure,
                                # single-source, audit distinctness, tests
```

Refetching (network, ≤2 req/s, descriptive User-Agent):
`scripts/fetch_frame.py`, then `scripts/sample_fetch.py pilot|main`,
`scripts/sensitivity.py`, `scripts/audit_draw.py`, `scripts/analyze.py`,
`scripts/build_figures.py`.
