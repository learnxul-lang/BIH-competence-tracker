# Mastery learning release — LE001–LE050

## Scope and integrity

The supplement is optional, initially covers Common Data Foundations (34 labs), and is versioned independently. The existing 188 required practice items, official activity keys, 80% mastery gate, 65% phase/capstone thresholds and historical submissions/grades are unchanged. Migration 0006 only creates two separate tables. New examples are repository-authored; student code runs in the existing browser sandbox, never on the Django server. The shared study guide appears in published departmental readers; this is not a claim that all nine departments have fully authored mastery curricula.

## Delivered functionality and remaining work

| Priorities | Delivered | Limitations / acceptance |
|---|---|---|
| LE001–010 | Distinct objective, prerequisite check, extra explanations, glossary, two worked examples, workplace context, existing analogies and syntax, debug correction, recap in every foundation topic. | Human instructional review and learner outcomes pending. |
| LE011–018 | Every topic has existing guided trace and editable sandbox plus new two-case compare panel, predict/reveal/explain and debug activity. | Not 34 newly built topic-specific scientific simulations, not a general line-by-line interpreter debugger, variable-memory instrumentation or unlimited parameter visualizer. Seven existing BILM visuals unchanged. Custom simulation work remains. |
| LE019–020 | Reviewer can verify a curated video's start/end in seconds per topic; approved ranges appear in the inline player. Topic-specific after-video activity. | No invented timestamps or automatic claims of video verification; reviewers must view the actual video. |
| LE021–030 | Additional 353 constructed formative questions expected (includes 34 diagnostic checks; exact bank size checked in CI), three levels, 34 debugging cases, code reconstruction where example has at least three lines, saved independent coding scenarios, nested hints, next-question selection, feedback and topic/syntax mapping. | Below proposed 30 reviewed questions per topic. Free code is self-reviewed; no new automatic arbitrary-code scoring. Output questions compare exact printed Python text. |
| LE031–040 | Separate per-user saved latest question responses, due intervals, incorrect-response revision links, cumulative due-topic list, cross-device checkpoint, optional challenge, reflection. | No longitudinal retention analytics, adaptive AI or validated knowledge retention outcome; practice is voluntary. |
| LE041–049 | Versioned JSON teaching schema and question construction, coverage tests, executable authored-output checks (CI only), administrator approval and shared feedback, no-JS reading and native form alternatives, reduced motion unchanged. | Automated checks do not establish full pedagogical alignment or visual/accessibility acceptance; external video bandwidth remains. Human review is advisory for supplemental materials; the current review state is shown, not an official endorsement. |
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

The supplemental content version incorporates the authored supplement and existing teaching dependencies. Historical versions are kept in Git and prior learner rows remain in the database; a changed supplement does not migrate or reinterpret prior responses. Review approval does not replace independent assessment. 
