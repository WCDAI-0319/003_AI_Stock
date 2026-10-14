# Working rules

- Read README.md → CENTRAL/CURRENT_STATUS.md → the exact active TASK, then MODEL/LATEST_MODEL.md when strategy work is involved. Reuse RESULTS/RESEARCH_INDEX.md to locate completed research.
- This repository is WCDAI-0319/003_AI_Stock. WCDAI-0319/002_TW_Stock, TW_Stock/DATA, Initial_Files and all their children are read-only; never push to002.
- Keep all new work under this checkout (it is inside AI選股/research_output). Runtime outputs, local paths, caches and logs go toDATA/local; never overwrite an existing wallet or an original research artifact.
- Preserve immutable FREEZE bytes and current calculation identities. New strategy research uses a new working copy/version; no silent rewrite of reported parameters or previously exposed2026 classification.
- Do not rerun completed studies. Exact data/configuration results are reused; tests use synthetic examples. Checkpoint progress and evidence before a handoff.
- For dispatch, resume, handoff or changing an executor, read CENTRAL/DISPATCH_CONTRACT.md. Use host Agent tools after preparing one TASK; preparation is not admission or execution. One main writer per change scope; reuse suitable existing agents and compute shared inputs/results once.
- For model/effort selection, read CENTRAL/AI_RUNTIME_LEVELS.json; for selecting repo Skills or Jev, read CENTRAL/SKILL_ROUTING_POLICY.json. tools/dispatch.py requests a route; record observed runtime separately. Astra/Max/Pro require direct user choice.
- For writes, Git, retention or cleanup, read CENTRAL/WORKSPACE_POLICY.md. Project objectives/constraints belong to CENTRAL/SPEC.md. No Job authorization, dispatch branch, locks or ACK lifecycle is inherited.
- Research fills, synthetic corporate units, odd-lot prices, bank timing and capacity remain assumptions. Keep economic cash, settled cash, receivables, payables and pre-open reservations distinct.
- Never commit .env, credentials, raw input packages, local absolute-path settings, caches or temporary output. Raw inputs use DATA indexes; conclusions and research history live in the original RESULTS report reached from RESEARCH_INDEX. HISTORY retains cold legacy evidence without a new duplicate narrative.
- Main runtime: CODE/run_c1.py. Checks: tools/run_tests.py and tools/verify_package.py. CODE's imported dated modules preserve dependency locations and frozen math; archival scripts inHISTORY are not operational entry points.
