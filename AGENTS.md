# Research rules
Never treat anomaly scores as probabilities of exotic physics. Preserve source provenance, time standards, units, quality masks and instrument dependencies. Never silently impute missing observations. Search all usable coverage, retain flagged observations and overlapping candidates with provenance, and treat environmental context as an explanatory covariate rather than an automatic veto. Separate discovery, attribution and validation. Calibrate the full search including all adaptive choices. Start with known-event replay and negative controls. Monitor registry entries are unverified candidates, not independent instruments. Do not claim real detections from synthetic tests.

## Maintaining agent instructions

- Read this file, docs/goal.md, and applicable nested AGENTS.md files before working. More specific directory guidance supplements the root rules.
- Keep root instructions concise and repository-wide. Put subsystem-specific rules in the nearest relevant directory's AGENTS.md; link detailed reference documents rather than duplicating them.
- When a correction, recurring failure, newly established convention or architectural decision would help future agents, update the appropriate AGENTS.md in the same change. Record durable actionable rules, not session logs or speculative conclusions.
- Check instructions against actual code, tests and CI; remove obsolete or contradictory guidance. Do not weaken scientific safeguards or bypass tests to make work pass.
- Preserve user decisions and document unresolved questions in docs rather than silently inventing policy.
- Before finishing a task, check whether instructions or documentation need updating.

## Contribution workflow

- Check existing GitHub issues, branches and PRs before starting overlapping work. Link relevant issues and avoid duplicating active work.
- Commit routine changes directly after testing. Open a PR only when it helps run CI. Do not overwrite concurrent changes.
- Keep changes focused. Run relevant tests and linters before committing; when execution is unavailable, disclose that and inspect CI when possible.
- For complex changes, add end-to-end tests of observable inputs and outputs rather than internal implementation details.
- Use scoped conventional commits and complete PR descriptions with changes, validation, limitations and models/platforms used.
- Include exactly one Co-authored-by trailer per contributing model/platform pair, preserving human trailers. Format: Co-authored-by: MODEL NAME/VERSION (AGENT PLATFORM) <COAUTHOR EMAIL>. Use unknown for unavailable model details and agent@example.invalid when no configured email exists. Do not duplicate automatically generated trailers.
- All repository documents are public; never commit secrets or confidential data.


## Repository structure and documentation

- `grid/`: scientific ingestion, normalization, modeling and search implementation.
- `tests/`: unit and end-to-end regression tests.
- `.github/workflows/`: automated validation and operational workflows.
- `monitors.csv`: canonical candidate monitoring registry.
- `docs/`: durable mission, architecture, research, monitor references, operations and experimental results. Read `docs/AGENTS.md` before adding or editing documentation.

Never commit point-in-time plans, progress snapshots or temporary handoff documents. Track transient work in GitHub issues and PRs; keep repository documentation current and durable.

## Sensor discovery and research

Read docs/research/sensor-discovery.md and docs/research/opportunistic-sensing.md when proposing new sensors or detection methods. Maintain the canonical monitor inventory and explicit dependency relationships. Distinguish speculative candidates from verified integrations; prioritize privacy-preserving aggregate or consented data. Never infer independence from sensor count alone.
