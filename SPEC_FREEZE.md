# P078 TrustGap — SPEC FREEZE

Frozen 2026-12-24, after the pilot non-degeneracy check and before the main
sample was fetched. Definitions below were not changed after freezing.

## Supersession

P078 was originally registered 2026-11-29 as ComplexityTransfer (LLM code
complexity controllability, theory type, NO-GO at R0; Drive folder
`1J_N3geO0foKZGKopFtWGnsPoxoI2IWxz`). Under the current strategy correction
that topic is superseded by TrustGap, a real-data/tool measurement. The old
folder is left untouched; the factory index records the supersession.

## Question

Among the most-downloaded Open VSX extensions, how many code-bearing
extensions' latest manifest carries no Workspace Trust declaration
(`capabilities.untrustedWorkspaces`)?

Scope limit, stated up front: this measures the **declaration gap only**.
An undeclared code-bearing extension is disabled by default in VS Code
Restricted Mode, so the gap is an availability/triage signal (users must
trust the workspace or override per-extension to use it while browsing
unfamiliar code). It is **not** evidence that an extension is unsafe, and
a declaration is not evidence that an extension is safe.

## Frame and sample

- Frame: ecosyste.ms packages API, registry `open-vsx.org`,
  `sort=downloads&order=desc`, top 15,000. `per_page` is capped at 1000
  (`per_page=1001` returned 1000 items, verified 2026-12-24), so 15 pages.
  A descriptive User-Agent is sent (the API blocks default agents).
  Frame size obtained: 15,000; case-insensitive duplicates: 0; downloads
  had 2 adjacent inversions (max +243) from mirror drift during the fetch,
  recorded in `data/frame.json`.
- Pilot: 48 extensions, 12 per stratum, seed 7801. Result: truly_unresolved
  28, declared_limited 7, declared_true 3, declared_false 1, codeless 9,
  deprecated 0, fetch_error 0. Per-stratum headline (truly / code-bearing
  non-deprecated): S1 8/11 = 72.7%, S2 2/7 = 28.6%, S3 10/12 = 83.3%,
  S4 8/9 = 88.9%. Non-degenerate (gradient present, neither 0% nor 100%),
  so the study proceeds as designed; the trusted-publishing pivot is not
  needed (that field is still recorded per extension).
- Main sample n=550: census of ranks 1–100, plus 150 random extensions from
  each of ranks 101–1000, 1001–5000, 5001–15000. Seed 20261224.
- Strata: S1 1–100 (N=100, census), S2 101–1000 (N=900),
  S3 1001–5000 (N=4000), S4 5001–15000 (N=10000).

## Latest-version rule (verified, not guessed)

Endpoint semantics were read from the official OpenAPI document
https://open-vsx.org/v3/api-docs on 2026-12-24:
`GET /api/{namespace}/{extension}` provides "metadata of the latest version
of an extension"; `/{version}` a specific version; `/{targetPlatform}` the
latest version for a platform (enum: win32-x64, win32-ia32, win32-arm64,
linux-x64, linux-arm64, linux-armhf, alpine-x64, alpine-arm64, darwin-x64,
darwin-arm64, web, universal). Metadata fields used: `version`,
`targetPlatform`, `preRelease`, `deprecated`, `versionAlias`,
`downloadCount`, `timestamp`, `files.manifest` (the package.json URL),
`publishedWithTrustedPublishing`.

Empirical notes from the pilot, frozen into the design: the registry's
latest alias can resolve to a pre-release build (`preRelease=true`,
`versionAlias` containing both `latest` and `pre-release`) and to a
non-universal target-platform build of that version. We measure the
registry-resolved latest as served, record both flags per row, and run
pre-registered sensitivities excluding pre-release-latest rows and
non-universal rows (filters hard-coded and unit-tested in
`scripts/sensitivity.py` / `tests/test_sensitivity.py`).

## Fetch rule

Two requests per sampled extension (latest metadata, then its
`files.manifest`), shared rate limiter ≤ 2 requests/second, descriptive
User-Agent. HTTP 429 stops the run and is reported, never retried silently.
Other failures (e.g. 404 for removed extensions) become `fetch_error` rows.
Every metadata and manifest payload is stored in the snapshot with its
SHA-256, so classification is reproducible offline.

## Classification (frozen, anti-inflation)

Precedence: fetch_error > deprecated > codeless > declared/truly.

- `declared_true` / `declared_limited` / `declared_false`:
  code-bearing, not deprecated, and
  `capabilities.untrustedWorkspaces.supported` is exactly `true`,
  `"limited"`, or `false`. **False is an explicit declaration** (the
  extension states it must stay disabled in Restricted Mode) and is never
  counted as a gap.
- `truly_unresolved`: code-bearing (non-empty string `main` or `browser`),
  not deprecated, and no valid declaration. A present-but-invalid
  declaration (`capabilities` not an object, `untrustedWorkspaces` not an
  object, `supported` missing or not in {true, false, "limited"} — e.g.
  the string `"true"` or `1`) counts here with an `invalid_declaration`
  flag, disclosed and removed in a sensitivity.
- `codeless`: no `main`/`browser` entry point (themes, grammars, language
  packs, extension packs without code). Separate class; never in the
  headline numerator or denominator. Its declaration status is still
  recorded for decomposition.
- `deprecated`: registry metadata `deprecated=true`. Separate class.
- `fetch_error`: metadata/manifest could not be fetched or parsed.
  Excluded from percentage denominators, disclosed in composition.

**Headline** = frame-weighted share of `truly_unresolved` among
code-bearing, non-deprecated, successfully fetched extensions (ratio
estimator). The frame-weighted composition over all classes (denominator:
all sampled extensions) is reported alongside; unweighted sample counts are
only ever shown parenthetically as n.

Artefact flags recorded per row and quantified, never deducted post hoc:
extensionPack (and extensionPack-only), web-only (`browser` without
`main`), contributes themes/grammars/languages, `vscode` namespace
(built-in-style language extensions), invalid declaration, pre-release
latest, non-universal target platform.

## Estimation

Per-stratum percentages are k/n directly. Sampled strata get 95% CIs with
the standard SRSWOR finite-population correction
`Var(p) = (1 - n/N) * p(1-p)/(n-1)`; the census stratum has no error bar.
Frame-weighted composition and the headline ratio use stratified
linearisation (delta method) with the same FPC. Percentages are computed
from k/n and rounded to one decimal consistently with `summary.json`,
the single source for every number in the paper and summaries.
Mechanical confounds (codeless share by stratum, deprecated, publisher
concentration, latest-version age) are decomposed frame-weighted; any
gradient narrative must strip the constructive component (e.g. built-in
codeless language extensions concentrated in S2).

## Audit

Random 40 `truly_unresolved` cases (seed 7802) read individually with an
independent manual note each (single annotator, disclosed; no templated
notes), plus 20 declared and 20 codeless cases drawn the same way.
Downloads reconciliation: frame `downloads` vs Open VSX `downloadCount`
for every sampled row (ratio distribution + spot checks).

## CLI contract

`trust-gap namespace/name [--version V] [--target-platform TP] [--json]`
uses the identical classifier and latest resolution. Exit 1 iff
`truly_unresolved`; exit 2 on any fetch/parse failure (404, 429, malformed
manifest, bad id, or a `--version` the registry does not return verbatim —
never a silent fallback to latest); exit 0 otherwise.

## R1 revision addendum (2026-12-24, definitions unchanged)

Gemini final review R1 (REVISE) corrections, no frozen definition changed:
(1) Prior art: Edirimannage et al. Section V-E reports 542/52,880
extensions with `supported: true`; the R1 draft's "no declaration rate"
claim was wrong (camelCase-only search) and is withdrawn in paper and
NOVELTY_REVIEW, with the accurate comparison (true-only, Marketplace,
codeless-included vs our true/limited/false/missing, Open VSX,
code-bearing denominator). (2) Single source: `summary.json` now carries
frame quality (2 inversions, max +243, rank-1 name/downloads, rank-15,000
downloads) and artefact sample counts (pre-release 27 incl. 17 in S1;
non-universal 39, of which 2 outside the headline denominator, hence
sensitivity removes 37; trusted-publishing 24), all recomputed and
asserted in `verify_all.py`. (3) Per-stratum CI FPC now uses the stratum
sample size (standard 1-150/N) rather than the domain denominator
(S2 CI 61.1-77.2, S4 81.7-93.2; headline unchanged). (4) `fetch_manifest`
refuses non-https manifest URLs; RateLimiter first wait never sleeps.
