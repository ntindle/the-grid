# Documentation guidelines

## Structure

- `docs/goal.md`: enduring mission, scientific hypotheses, research proposals and success criteria.
- `docs/architecture/`: system design, interfaces, data contracts and architectural decisions.
- `docs/research/`: literature, physical models, statistical methods and reproducible experimental protocols.
- `docs/monitors/`: source-specific access, calibration, coverage and integration references; keep the root monitors.csv as the canonical inventory.
- `docs/operations/`: setup, deployment, monitoring, troubleshooting and runbooks.
- `docs/results/`: reproducible experimental reports, including negative results, with data and code provenance.

Create directories as needed; do not create empty placeholder documents. Link related documents and maintain a single authoritative location for each topic.

## Durable documentation only

- Do not commit point-in-time implementation plans, sprint plans, task lists, progress snapshots, handoff notes, temporary investigations or session summaries as documentation. Use GitHub issues, PRs and their comments for transient coordination.
- Describe the actual implemented system in reference documentation. Clearly distinguish proposed research hypotheses and enduring design goals from implemented capabilities.
- Keep goals and acceptance criteria stable and outcome-oriented, not tied to a particular session, date or agent.
- Historical scientific observations, dated experimental results and architectural decision records are legitimate durable evidence, not transient plans. Preserve their provenance and limitations.
- Update existing authoritative documents instead of creating dated copies or duplicating content. Remove stale instructions when the implementation changes.
- Keep instructions for agents in the nearest applicable AGENTS.md, not scattered through reference documents.
- Before completing a change, verify affected documentation and links. Never claim tests, observations or capabilities that have not been verified.
- All documentation is public. Never include secrets, confidential material or restricted raw data.

Keep speculative sensing proposals in docs/research/ and source qualification references in docs/monitors/. Link them from goal.md when they extend the enduring mission. Maintain explicit evidence and access status; do not confuse a candidate with an operational sensor.

Maintain research/benchmark-events.csv and monitors/archive-candidates.csv as durable candidate catalogs. Record provenance, verification status and coverage as evidence becomes available; do not present date anchors as precise event times. Keep the root monitors.csv canonical for monitor inventory. Follow research/literature-driven-discovery.md for evidence extraction and archive qualification.
