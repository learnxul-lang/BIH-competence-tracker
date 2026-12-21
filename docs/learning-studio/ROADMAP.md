# Learning Studio — development and release gates

Status: V0.1 pilot implementation, with initial V0.2/V0.3 features. No later release is marked complete. Target: existing BIH Learning host only. Preserve all grades, submissions, assessment contracts and notes.

## V0.1 — audio/dialogue
Pilot: discrete and continuous data, source v4-00-quantitative-and-qualitative-data. Ten reviewed-in-code dialogue turns, device speech preview, transcript, offline Gemini clip generator. Gate: review source coverage and hear all recorded voices for naturalness, accuracy, pronunciation and turn consistency. Record duration and costs. The preview is not NotebookLM audio.

## V0.2 — synchronised visuals
Use approved scene IDs bound to dialogue turns, deterministic data charts/diagrams, accessibility descriptions and actual playback events (not estimated timestamps). Gate: check every scene against source, replay/seek and verify synchronization. Fine-grained cue timing and full chart animations are subsequent work.

## V0.3 — platform player
Feature-flagged pilot route on existing approved learning host, link from CDF, play/pause, speed, transcript, chapter navigation, audio-only visual toggle, reduced-motion CSS. Gate: browser tests on mobile/desktop, keyboard/screen reader checks, low-bandwidth tests, CSP and production verification. No database migration.

## V0.4 — Markdown production pipeline
Read approved CDF and DS101 source versions only. Generate structured draft dialogue with source anchors, objectives, scene IDs, misconception checks and application examples; validate against schema and compare content coverage; never accept model-generated executable code or arbitrary asset URLs. Record source digest, script digest, provider/model/voice, asset checksums, duration, review status and cost. Store review artifacts privately; publish immutable approved assets. Gate: source-grounded output, review workflow, retry and quota handling; never send learner data to providers.

## V0.5 — Common Data Foundations
Inventory every approved lesson and map objectives to one or more short episodes. Use deterministic scenes for data types, Python, NumPy, pandas, data cleaning, SQL, EDA and competency applications. Audit coverage and source accuracy, publish in batches with low-bandwidth audio.

## V0.6 — DS101
Convert all published modules, preserving code and equations. Include scientific problem framing, SQL, data structures, linear algebra, calculus/optimisation and probability. Check formulas and visuals independently. Use the authoritative DS101 source and avoid duplicating curriculum or assessment records.

## V0.7 — interactive episode
Pause at an approved simulation or independent prediction checkpoint. Restore playback to exact cue, permit replay, keep assessed work protected. No automatic grade or competency completion from watching.

## V0.8 — multilingual and personalised access
Human-reviewed translations, mathematical terminology, captions, optional pacing and prerequisite explanations; no fixed learning-style diagnosis. Establish privacy, fairness, bandwidth, accessibility and costs.

## V1.0 — release
All approved CDF/DS101 episodes covered, academic/visual/audio QA, accessibility, security, performance and regression tests pass; production verified on the normal BIH Learning host only. Track playback reliability and accessibility with minimal, consent-appropriate analytics. Retain Markdown and labs as authoritative. Research efficacy requires separate study and is not implied by engineering release.

## Pilot setup
Set BIH_LEARNING_STUDIO_ENABLED=true in an isolated preview environment; existing public learning and host conditions must also be satisfied. The route is /learn/studio/discrete-continuous-data/. No API key is needed to try device speech (browser support and voices vary). Set GEMINI_API_KEY and GEMINI_TTS_MODEL in a trusted local environment; choose a TTS model actually enabled in the Google AI account, and optionally STUDIO_LEARNER_VOICE/STUDIO_FACILITATOR_VOICE. Run python scripts/generate_learning_studio_audio.py. Never put secrets in GitHub, browser code, chat, or media files. Generation may incur costs. The script creates review clips; listen to each clip and check pronunciation, timing and completeness before copying reviewed WAV files to project/learning/static/learning/studio-audio/. Remove stale review clips before generating from a changed script. For production use a reviewed media manifest and object storage/CDN with compressed audio, rather than a large WAV corpus in Git. The browser uses clips if present, otherwise attempts device TTS. Run python project/manage.py test learning.test_learning_studio and the full CI suite before approval.

Gemini TTS reference: https://ai.google.dev/gemini-api/docs/speech-generation
