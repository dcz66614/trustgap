# P078 TrustGap — Results summary

All numbers from `results/summary.json` (single source), fetched 2026-12-24.

## Supersession

P078 was registered 2026-11-29 as ComplexityTransfer (theory, NO-GO; Drive
folder `1J_N3geO0foKZGKopFtWGnsPoxoI2IWxz`, left untouched). Per strategy
correction it is superseded by TrustGap: Open VSX Workspace Trust
declaration-gap measurement + `trust-gap` triage CLI.

## Headline

**87.0% (95% CI 82.9–91.1%, frame-weighted)** of code-bearing,
non-deprecated extensions among the top-15,000 Open VSX extensions by
downloads have no valid `capabilities.untrustedWorkspaces` declaration in
their latest manifest (truly unresolved). Declared-any is 13.0%.

Boundary: undeclared extensions are disabled by default in Restricted
Mode. This is a declaration/availability gap, not evidence of insecurity;
a declaration is not evidence of safety.

## Design

- Frame: ecosyste.ms open-vsx.org, downloads desc, top 15,000
  (`per_page` cap 1000, 15 pages, descriptive User-Agent; 0 duplicates,
  2 adjacent download inversions from mirror drift).
- Pilot 48 (12/stratum, seed 7801): truly 28, declared 11, codeless 9;
  per-stratum headline 72.7 / 28.6 / 83.3 / 88.9% — non-degenerate, no pivot.
- Main n=550 (seed 20261224): census ranks 1–100 + 150 each from
  101–1000, 1001–5000, 5001–15000. Latest metadata + `files.manifest`,
  ≤2 req/s, no 429; snapshot SHA-256 per payload.
- Anti-inflation: headline denominator excludes codeless and deprecated;
  `supported: false` counts as declared.

## Strata (truly unresolved / code-bearing non-deprecated)

| Stratum | Ranks | k/n | % | 95% CI |
|---|---|---|---|---|
| S1 census | 1–100 | 47/94 | 50.0 | — |
| S2 | 101–1000 | 74/107 | 69.2 | 60.9–77.4 |
| S3 | 1001–5000 | 113/125 | 90.4 | 85.3–95.5 |
| S4 | 5001–15000 | 111/127 | 87.4 | 81.6–93.2 |

## Composition (frame-weighted; sample n in parentheses)

- truly_unresolved 72.7% (345)
- declared_limited 4.6% (43)
- declared_true 3.6% (35)
- declared_false 2.7% (30)
- codeless 11.5% (69)
- deprecated 1.3% (8)
- fetch_error 3.6% (20, all HTTP 404)

Sums to 100.0%.

## Decomposition / artefacts (frame-weighted, quantified not deducted)

- Codeless share by stratum: S1 6.0%, S2 19.3%, S3 12.0%, S4 10.7%.
  All 14 sampled `vscode/*` rows are in S2 (9 codeless, 5 declared_true);
  vscode namespace is 0.6% of frame, 3.1% of codeless.
- Extension-pack-only 1.1% of frame; among truly: extension pack 0.8%,
  web-only 0.9%, invalid declaration 0.2% (one case:
  BroadcomMFD/hbjs, `supported: "always"`).
- No sampled codeless extension carried a declaration.
- Latest resolution: pre-release-latest 1.2% frame-weighted (sample 27,
  17 in S1); non-universal platform latest 4.6% (sample 39);
  trusted-publishing latest 1.8% (sample 24).
- Age: median latest-version age (sample) declared 20 days vs truly
  122 days; >2y share 8.3% vs 13.3%.
- Publishers: 467 distinct in sample; largest vscode (14), ms-vscode (11).
- Downloads reconciliation (n=530): median Open VSX/frame ratio 1.0083;
  92.3% within 5%, 99.8% within 25%.

## Sensitivities (headline after hard-coded exclusion filters)

Base 87.0%; exclude pre-release-latest 87.2%; non-universal-latest 87.0%;
invalid declaration 87.0%; extension pack 87.2%; web-only 86.9%;
vscode namespace 87.2%; stale latest >2y 86.1%.

## Audit

Seed 7802, single annotator: 40 truly + 20 declared + 20 codeless read
individually with independent manual notes (`data/manual_audit.json`);
80/80 agree with the classifier.

## CLI

`trust-gap namespace/name [--version V] [--target-platform TP] [--json]`;
exit 1 iff truly_unresolved, 2 on fetch/parse failure (incl. 404/429 and
`--version` mismatch — no silent latest fallback), 0 otherwise. Same
classifier and latest resolution as the measurement.

## Unverified

- Declaration correctness (a `true` claim taken at face value).
- Marketplace population (Open VSX only).
- Novelty search was web search, not exhaustive bibliographic review.
- Frame is an ecosyste.ms mirror snapshot; boundary drift possible.
- Audit single-annotator.
