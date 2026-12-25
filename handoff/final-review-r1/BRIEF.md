# P078 TrustGap — final review R1 brief

Please review this project independently. **Think independently; do not
defer to the author's framing.** If a definition, estimator or claim is
wrong or inflated, say so plainly and show why. Do not soften findings to
agree with the brief.

## Coverage declaration

Attachments (10): paper.pdf, paper.tex, RESULTS_SUMMARY.md,
summary.json, SPEC_FREEZE.md, NOVELTY_REVIEW.md, UNIT_TEST_REPORT.md,
core.py, cli.py, fetch.py. The full release (data snapshot with per-payload
SHA-256, scripts, tests, figures, audit notes) is in the P078-trustgap
Drive folder. **If you cannot read an attachment, say so explicitly; do
not pretend to have read it.** Numbers below are from summary.json,
the single source.

## Claim under review

Headline: **truly unresolved = 87.0% (95% CI 82.9–91.1%,
frame-weighted)** of code-bearing, non-deprecated extensions among the
top-15,000 Open VSX extensions by downloads have no valid
`capabilities.untrustedWorkspaces` declaration in their latest manifest.
Codeless extensions (11.5% frame-weighted) and deprecated (1.3%) are
separate classes outside the denominator; `supported: false` counts as
declared (2.7%). Composition: truly 72.7%, limited 4.6%, true 3.6%,
false 2.7%, codeless 11.5%, deprecated 1.3%, fetch error 3.6% (all 404).
Strata: S1 census 50.0% (47/94, no error bar), S2 69.2% (74/107),
S3 90.4% (113/125), S4 87.4% (111/127). Sample n=550 (census 100 + 3×150),
seed 20261224; pilot 48 seed 7801 non-degenerate; audit 40+20+20 seed 7802
single annotator, 80/80 agree; sensitivities 86.1–87.2%. Boundary stated
throughout: undeclared = disabled by default in Restricted Mode, a
declaration/availability gap, not evidence of insecurity.

P078 supersedes the original ComplexityTransfer registration (2026-11-29,
NO-GO, Drive folder 1J_N3geO0foKZGKopFtWGnsPoxoI2IWxz, left untouched).

## Please check specifically

1. Classification anti-inflation: codeless/deprecated exclusion,
   false-as-declared, invalid-declaration handling, grammar-heavy
   extensions with a `main` counted code-bearing.
2. Estimators: FPC CIs, census handling, frame-weighted ratio estimator,
   sensitivity exclusions keeping stratum weights.
3. Gradient narrative: head/tail split vs dose-response; codeless S2 spike
   and vscode-namespace concentration; age/maintenance confound.
4. Latest-version resolution: pre-release and non-universal platform
   variants; is measuring registry-resolved latest defensible?
5. Audit quality: are the 40 manual notes real per-case readings?
6. CLI/paper consistency and exit-code contract (core/cli/fetch attached),
   including `--version` no-silent-fallback.
7. Novelty: any published Workspace Trust declaration-rate measurement we
   missed? Is the increment over arXiv:2411.07479 stated honestly?
8. Paper: numbers vs summary.json, figure labels, overclaims.

## Unverified list (author-declared)

- Declaration correctness not audited (a `true` claim taken at face value).
- Marketplace population not measured (Open VSX only).
- Novelty search was web search, not exhaustive bibliographic review.
- ecosyste.ms mirror frame as of 2026-12-24; boundary drift possible
  (downloads reconciliation median ratio 1.0083).
- Audit single-annotator; categories are judgement, not ground truth.
- Fetch errors (20, all 404) excluded from headline denominator.

## Verdict format

End with a literal line, exactly one of:

FINAL_VERDICT: PASS

FINAL_VERDICT: FAIL

followed by the blocking issues if FAIL. A PASS with minor comments is
welcome; list them separately from blocking issues.

请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。
