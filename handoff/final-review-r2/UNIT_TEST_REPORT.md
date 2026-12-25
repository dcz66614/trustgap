# P078 TrustGap — Unit test report

Run 2026-12-24. No pytest in the VM; tests are plain functions executed by
the runner in `scripts/verify_all.py` (also runnable under pytest).

## Suites

- `tests/test_trust_gap.py` (22 tests): classifier (declared
  true/limited/false with false-as-declared, undeclared code-bearing,
  browser-only web-only, codeless theme/grammar, codeless-with-declaration,
  empty/non-string main, deprecated precedence, capabilities non-dict,
  untrustedWorkspaces non-dict / missing supported, illegal supported
  values `"true"`/`1`/`0`/`None`/`"full"`, malformed manifest,
  extensionPack-only flag); id parsing (valid + 8 invalid forms);
  metadata URL variants incl. targetPlatform validation; fetch behaviour
  with fake openers (descriptive User-Agent asserted, `--version` mismatch
  refuses latest substitution, 404/429 as FetchError with status); CLI exit
  codes (1 truly, 0 declared_false/codeless/deprecated, 2 404/429/bad id,
  `--version` passed through and mismatch exits 2); R1 additions:
  non-https `files.manifest` URL refused, RateLimiter first wait no delay.
- `tests/test_sensitivity.py` (7 tests): denominator membership and each
  hard-coded exclusion predicate exactness (pre-release latest,
  non-universal latest, invalid declaration, extension pack, web-only,
  vscode namespace incl. case and ms-vscode non-match, stale latest >2y
  incl. missing timestamp).

## Result

29/29 pass (see `scripts/verify_all.py` output; it also checks offline
reclassification of all 550 snapshot rows, weighted closure, single-source
headline presence in paper/summary, and audit-note distinctness).

## Paper build

`pdflatex paper.tex` twice: 5 pages, 0 overfull boxes, 2 figures visually
checked (labels not overlapping or clipped; census stratum has no error
bar). TeX Live installed via apt in the VM for this build.
