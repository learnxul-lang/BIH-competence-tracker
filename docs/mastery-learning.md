# Mastery learning release — LE001–LE050

## Scope and integrity

The supplement is optional, initially covers Common Data Foundations (34 labs), and is versioned independently. The existing 188 required practice items, official activity keys, 80% mastery gate, 65% phase/capstone thresholds and historical submissions/grades are unchanged. Migrations 0006 and 0007 create three separate optional learning/review/history tables. New examples are repository-authored; student code runs in the existing browser sandbox, never on the Django server. The shared study guide appears in published departmental readers; this is not a claim that all nine departments have fully authored mastery curricula.

## Delivered functionality and remaining work

| Priorities | Delivered | Limitations / acceptance |
|---|---|---|
| LE001–010 | Distinct objective, prerequisite check, extra explanations, glossary, two worked examples, workplace context, existing analogies and syntax, debug correction, recap in every foundation topic. | Human instructional review and learner outcomes pending. |
| LE011–018 | Every topic has existing guided trace and editable sandbox plus new two-case compare panel, predict/reveal/explain and debug activity. | An opt-in browser execution trace now displays actual line events and local values from the editable guided program (up to 60 events, bounded report). It is not a full debugger, arbitrary object-memory inspector or 34 bespoke scientific simulations. Seven existing BILM visuals unchanged. Custom simulation work remains. |
| LE019–020 | Reviewer can approve up to 12 non-overlapping ranges in curated videos per topic; approved ranges appear in inline players. Topic-specific after-video activity. | No invented timestamps or automatic claims of video verification; reviewers must view the actual video. |
| LE021–030 | Additional 353 constructed formative questions expected (includes 34 diagnostic checks; exact bank size checked in CI), three levels, 34 debugging cases, code reconstruction where example has at least three lines, saved independent coding scenarios, nested hints, next-question selection, feedback and topic/syntax mapping. | Below proposed 30 reviewed questions per topic. Open-ended code is self-reviewed. Written repair questions compare syntax trees without server execution; equivalent literal formatting is accepted for printed-output questions. |
| LE031–040 | Separate per-user latest responses and append-only attempts, due intervals with delayed recall enforcement, concept-grouped revision links, cumulative due-topic list, cross-device checkpoint, optional challenge, reflection. | No longitudinal retention analytics, adaptive AI or validated knowledge retention outcome; practice is voluntary. |
| LE041–049 | Versioned JSON teaching schema and question construction, coverage tests, executable authored-output checks (CI only), administrator approval and shared feedback, no-JS reading and native form alternatives, reduced motion unchanged. | Automated checks do not establish full pedagogical alignment or visual/accessibility acceptance; external video bandwidth remains. Human approval is mandatory for release of each supplement. Original lessons and required practice remain available; private historical records remain readable. |
| LE050 | Shared five-stage guide in existing published lessons; reusable pilot architecture. | Seven other departments still need curated topic-specific content, banks, staged labs and validation. |

## Review before merge / release

- Verify CI on SQLite and PostgreSQL, migration check, test counts, 68 expected outputs, Node checks.
- Review all 34 notes, glossary, prerequisite diagnostics, examples, difficulty, answer explanations, and alignment to existing assessed concepts.
- Play the original curated videos before approving a time range; confirm rights, relevance and accurate boundaries.
- Test compare-case controls, keyboard, mobile, low-bandwidth fallback, no-JS form submission, browser runtime start/stop, and reduced motion.
- Verify learner cannot see another learner's notes/code and no optional response can advance official progression.
- Verify existing records survive migration; take production backup and deploy only after explicit approval.
- Review and mark approvals from Foundation question bank → Review supplementary mastery content. Personal reflections and challenge code are private; learner-entered experience feedback is shared only with BIH administrators.
- Human review, real browser playback and authenticated production checks have not yet been performed.

The supplemental content version incorporates the authored supplement and existing teaching dependencies. Historical versions are kept in Git and prior learner rows remain in the database; participants can view their archived records and paginated attempts without regrading or transferring prior schedules. Review approval does not replace independent assessment. 

## LQA001–LQA010 corrective release

| ID | Corrective implementation | Verification boundary |
|---|---|---|
| LQA001 | Early correct retries cannot increase streak or change an existing due date. | Delayed-recall test; no claim of measured learning retention. |
| LQA002 | Per-render randomized line order with signed, user/unit/version-bound layout and secret-derived permutation. | 23 existing reconstruction tasks; no new topics added. |
| LQA003 | Bounded literal-only comparison for structured outputs and numbers, preserving bool and collection type distinctions. | Raw printed prose and compound nonliteral output retain exact comparison. |
| LQA004 | All 34 repair exercises require typed corrected snippets with explicit goals; AST marking accepts structural equivalents. | Other valid algorithms can be explored in browser studio; no arbitrary server execution. |
| LQA005 | Append-only attempt events preserve answer, original expected response, feedback, timestamp and delayed recall. | No invented older attempt history; old latest-response records remain readable. |
| LQA006 | Approved version required before optional materials or study actions appear. | Administrators must actually review and approve each topic. No auto-approval. |
| LQA007 | Up to 12 verified ranges per topic across curated videos; validate bounds and overlaps. | Exact timestamps still require human review. |
| LQA008 | Concept tags and per-concept totals, current correctness, due counts and targeted links. | Rule-based recommendations, not validated adaptive learning analytics. |
| LQA009 | Private paginated history and archived version viewer. | No silent migration or regrading. |
| LQA010 | Opt-in browser-only actual execution trace of edited guided code, line/return/exception events and local values. | Native Python trace fixtures in CI; actual Pyodide playback and browser usability still require QA. |

The 353 supplemental items and 188 required items remain distinct. Release requires migrations 0006 and 0007, a production backup and instructor approval of each new supplement. No official assessment changes.

## Deployment ordering safeguard

All three new database tables must exist before optional mastery features query them. Existing foundation lessons remain usable before migrations; study, review and history endpoints return 503. Apply the original Django migrations after verifying a recovery point. No automatic approvals or migration execution. Superadmins bypass course prerequisites, not instructor approval of supplements.
