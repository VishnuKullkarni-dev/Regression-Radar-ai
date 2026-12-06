# Regression Radar — Goals

## Vision

Help engineering teams review GitHub pull requests with actionable, evidence-backed historical risk context while leaving every merge decision to humans. [F]

## Problem and users

Teams review changes without consistently seeing repository-history patterns such as recurring bug-fix hotspots, correlated files, test gaps, and relevant contributors. Regression Radar turns those signals into a deterministic risk-prioritisation score and recommendations. The score is not a failure probability. [F]

| Persona | Job to be done | Current pain / desired outcome |
|---|---|---|
| PR author | Find missing tests or related files before review | Faster, more complete self-review; no false assurance from a low score |
| PR reviewer | Prioritise attention using concrete history evidence | Less context hunting; each finding links to verifiable repository data |
| Engineering maintainer | Roll out a review aid across selected repositories | Low setup burden, least-privilege access, measurable adoption |

Internal engineering teams using GitHub PRs are the target audience. [A-001]

## North Star and measures

**North Star:** percentage of eligible pilot PRs where a reviewer records using at least one Regression Radar finding before the review decision. Measure manually in a 30-PR pilot; do not add source-content telemetry. [A-002]

| Objective / KR | Baseline → target | Date | Measurement source |
|---|---|---|---|
| O1: Improve review usefulness. KR1.1: Detect labelled high-risk cases | Baseline unknown → ≥80% recall and ≤20% false-positive rate on a held-out set of ≥50 labelled PRs | 2027-03-06 [A-003] | Offline, time-split historical replay; report confidence intervals and dataset limits |
| O1. KR1.2: Reviewer use | Baseline unknown → ≥60% of 30 eligible pilot PRs have a recorded finding used in review | 2027-03-06 [A-003] | Pilot tally; no code or comment-body collection |
| O1. KR1.3: Analysis latency | Baseline unknown → p95 ≤60 s for repos ≤100k commits on the pilot runner | 2027-03-06 [A-003] | CI job durations |
| O2: Protect repository data. KR2.1: Source exposure | Baseline: Gemini optional path sends structured findings only [F] → zero source-code or secret egress in privacy tests | Before pilot | Egress tests and code review |
| O2. KR2.2: Workflow authority | Baseline: workflow declares `contents: read`, `pull-requests: write` [F] → no write permission beyond PR comments; never approve, merge, or block | Before pilot | Workflow permission audit and integration test |
| O3: Make rollout supportable. KR3.1: Operability | Baseline unknown → ≥95% successful analyses across 30 pilot runs; all failures produce a visible diagnostic | 2027-03-06 [A-003] | CI run outcomes and failure review |

Targets are planning hypotheses, not measured current performance. [A-004]

## Guardrails

- 100% of published findings carry traceable evidence or an explicit unavailable/low-data state. [F]
- Zero autonomous PR approvals, merges, or blocking decisions. [F]
- Zero repository source code sent to external AI services; optional explanation receives structured findings only. [F]
- ≥90% of pilot reports complete without AI enabled. [A-003]
- No production or shared deployment of the API; local loopback use only, even with the new token and path controls. [R-001]
- No pilot repositories or real PR evaluation data are approved yet; use synthetic fixtures only until a privacy reviewer approves the protocol.
- The API is local-only and requires a bearer token from the process environment; do not expose it as a shared service.

## Scope: MoSCoW

| Priority | Scope |
|---|---|
| Must | Deterministic history analysis; four explainable signals; score, evidence, recommendations; CI report-only PR comment; low-data handling; least-privilege permissions; internal pilot evaluation |
| Should | Authenticated, repository-scoped web API; secure repo selection; persisted pilot metrics without source content; accessibility and operational dashboards |
| Could | Multi-provider SCM support; configurable team policies; hosted multi-tenant service after security and demand evidence |
| Won't (current horizon) | Auto-merge/approve/block; claim score is failure probability; send source code to an LLM; public SaaS launch; cross-repository source ingestion |

## Success and kill / pivot criteria

- **Pilot success:** KRs 1.1, 1.2, 2.1, and 2.2 pass; ≥95% run success; no unresolved critical security finding. [A-003]
- **Pivot:** after 30 eligible PRs, reviewer use <30% or high-risk recall <60%; interview users and change signal/report design before expanding rollout. [A-005]
- **Stop rollout:** any confirmed source-code/secret egress, cross-repository data exposure, unauthorized repository read, or autonomous merge/approval behavior; disable integration until fixed. [R-001, R-002]

## Non-goals

- Predicting production failures or replacing CI, tests, or human review.
- Ranking individual developers or inferring availability, quality, or performance.
- Building a general-purpose code-quality linter or an LLM code reviewer.
- Broad repository indexing or storing source code and diffs centrally.

## Assumptions

- **A-001:** Internal engineering teams using GitHub PRs are the primary users; the owner selected “internal company tool.” Validate with the pilot sponsor.
- **A-002:** Reviewer-use rate can be measured through a small, manual pilot sample without collecting PR text.
- **A-003:** Planning horizon is provisionally 12 weeks from 2026-12-06, ending 2027-03-06; capacity is provisionally 0.5 FTE. Sponsor and KPI owner remain TBD; confirm the exact deadline and staffing before M0 exit.
- **A-004:** Numeric quality and latency targets are proposed gates; current baselines have not been established.
- **A-005:** A 30-PR pilot is sufficient for a go / iterate decision, not statistical proof of general performance.
- **A-006:** No pilot repositories are approved. Use synthetic evaluation fixtures only until privacy approval; the local API uses an environment-configured key and has no shared deployment. Data residency, regulatory, and identity-provider requirements remain unconfirmed.
