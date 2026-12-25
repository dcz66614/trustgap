# P078 TrustGap — Final Review R2

- Reviewer: Gemini (Neon High), same conversation as R1:
  https://gemini.google.com/app/d4e4349d8e76b20e
- R1: FINAL_VERDICT: REVISE, 2026-12-24 16:01 GMT
  (factual misstatement of arXiv:2411.07479 — its Section V-E did
  measure 542/52,880 extensions with supported: true, missed by a
  camelCase field-name search; summary.json single-source gaps)
- R2: **FINAL_VERDICT: PASS**, 2026-12-24 16:06 GMT

## Basis (reviewer, paraphrased)
Both R1 blocking items and all minor items closed without moving the
preregistered frozen definitions; headline unchanged at 87.0%
(95% CI 82.9–91.1%). The arXiv misstatement was retracted and
replaced with an accurate comparison (542/52,880 supported:true on
VS Marketplace, true-only, codeless-inclusive denominator, no
download stratification, no Open VSX — not directly comparable to
this study's Open VSX frame-weighted true/limited/false/missing
measurement on a code-bearing denominator). summary.json now carries
the previously missing frame-quality fields (2 adjacent download
inversions, max +243, rank-1 meta/pyrefly 100,307,950, rank-15,000
1,372) and artefact sample counts (pre-release-latest 27 incl. 17 in
S1; non-universal-latest 39 with 2 outside the denominator, closing
39 − 2 = 37 against the sensitivity removal; trusted-publishing 24),
with verify assertions recomputing them. Stratum CIs now use the
standard whole-stratum FPC (S2 61.1–77.2%, S4 81.7–93.2%); Ref [2]
is the official Workspace Trust Extension Guide; fetch_manifest
rejects non-https URLs and RateLimiter no longer sleeps on first
call; 29/29 tests.

## Disclosed boundaries (unchanged)
Declaration correctness not audited (supported:true taken at face
value); Open VSX only, not VS Marketplace; single-annotator manual
audit; novelty search targeted, not exhaustive; fetch_error cases
excluded from the headline denominator. The measurement is a
declaration gap, not a claim that undeclared extensions are unsafe
(undeclared extensions are disabled by default in Restricted Mode).
Not pushed to GitHub; public release awaits Sam's approval.
