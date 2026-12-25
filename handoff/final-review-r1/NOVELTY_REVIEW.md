# P078 TrustGap — Novelty review (saturation check)

Read 2026-12-24. This is a measurement short paper plus a lightweight triage
CLI. It does not claim a systems contribution, a new security mechanism, or
that undeclared extensions are unsafe.

## What the official sources say

- VS Code Workspace Trust documentation
  (https://code.visualstudio.com/docs/editing/workspaces/workspace-trust,
  read 2026-12-24): Restricted Mode prevents automatic code execution;
  "extensions that have not explicitly opted into Workspace Trust are
  disabled by default in Restricted Mode"; authors may declare full,
  limited, or no support; users can override per extension with
  `extensions.supportUntrustedWorkspaces`. It also warns Workspace Trust
  cannot prevent a malicious extension from ignoring Restricted Mode — so a
  missing declaration is an availability/triage signal, not a safety verdict.
- Workspace Trust Extension Guide (linked from the page above; declaration
  shape also in the 1.56 release notes,
  https://code.visualstudio.com/updates/v1_56, read 2026-12-24):
  `capabilities.untrustedWorkspaces.supported` accepts `true` (enabled as
  before), `false` (remains disabled until trust is granted), or `"limited"`
  (some features supported, trust-sensitive ones gated, optionally via
  `restrictedConfigurations`). Extensions without a `main` entry point
  (themes, language grammars) do not require Workspace Trust — the basis for
  our codeless class.
- Open VSX (https://github.com/eclipse-openvsx/openvsx, read 2026-12-24):
  vendor-neutral open-source alternative to the Visual Studio Marketplace;
  public instance at open-vsx.org. API semantics from the official OpenAPI
  document https://open-vsx.org/v3/api-docs (read 2026-12-24).
- Open VSX trusted publishing (Eclipse Foundation blog,
  https://blogs.eclipse.org/post/tamas-cservenak/trusted-publishing-open-vsx,
  read 2026-12-24): OIDC-based short-lived publishing credentials replacing
  stored PATs; versions published this way are marked. This is the pivot
  topic that was pre-registered if the declaration measurement had been
  degenerate; the pilot was not degenerate, so trusted-publishing adoption
  is recorded only as a covariate (`publishedWithTrustedPublishing`).

## Closest prior measurement

Edirimannage et al., "Developers Are Victims Too: A Comprehensive Analysis
of The VS Code Extension Ecosystem", arXiv:2411.07479
(https://arxiv.org/html/2411.07479v1, read 2026-12-24). They analysed
52,880 third-party VS Code extensions from the Visual Studio Marketplace
with static and dynamic analysis; ~5.6% showed suspicious behaviour. Their
manifest analysis extracted dependencies, `extensionPack`,
`extensionDependencies`, and `capabilities` "to understand how they
influence the security posture" and to filter network-capable extensions.
Searching the full text: `untrustedWorkspaces` appears exactly once, in the
sample package.json listing (Listing 1, with the string value `"true"` —
itself not a valid declaration under the guide). **They did not measure the
Workspace Trust declaration rate**, its distribution by popularity, or the
code-bearing/codeless split. Their question was malicious/suspicious
behaviour; ours is declaration coverage on a different registry (Open VSX,
the registry VS Code forks actually use) with an anti-inflation denominator.

## Saturation check

Web searches run 2026-12-24: "untrustedWorkspaces declaration rate
extensions measured percent workspace trust adoption study"; "VS Code
Workspace Trust untrustedWorkspaces capabilities supported limited
documentation"; "Open VSX trusted publishing publishedWithTrustedPublishing
Eclipse blog". No published measurement of the `untrustedWorkspaces`
declaration rate (overall or by download tier) was found; results were the
official guide, blog explainers, and governance-tool marketing that reads
the field per installed extension without ecosystem statistics. This is a
web search, not an exhaustive bibliographic review (declared unverified).

## Increment, stated narrowly

1. First (to our knowledge) frame-weighted estimate of the Workspace Trust
   declaration gap among head Open VSX extensions, with the denominator
   restricted to code-bearing, non-deprecated extensions and `false`
   counted as declared — i.e. the number is not inflated by themes,
   grammars, or explicit opt-outs.
2. Decomposition of the gap's mechanical components (codeless share,
   built-in `vscode` namespace concentration, pre-release/platform latest
   resolution, publisher concentration, version age).
3. `trust-gap`, a small triage CLI sharing the exact classifier and latest
   resolution with the measurement, for maintainers and fork operators who
   want to check one extension (exit 1 iff truly unresolved).

Not claimed: that declaring support makes an extension safe; that
undeclared extensions are dangerous (they are disabled by default in
Restricted Mode); anything about the Visual Studio Marketplace population;
any causal story for the popularity gradient.
