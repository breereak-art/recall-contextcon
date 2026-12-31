# RECALL
### Which promises survive a policy correction?

**[Interactive judge replay](https://breereak-art.github.io/recall-contextcon/) · [77-second narrated demo](https://breereak-art.github.io/recall-contextcon/watch.html)**

**Open RECALL.html** directly in a modern browser. No sign-in, installation or network access is needed for the nine-step replay, filters or decision ledger. The page is derived from a recorded Meko Cloud Free run on December 31, 2026. It never contacts Meko. For the narrated, captioned walkthrough, play RECALL-demo.mp4.

**Run a new local scenario** with Python 3.11+ from this folder. Launch `python app.py`, visit http://127.0.0.1:8765/ and choose Try sandbox. Stop with Ctrl+C. Use the numeric address. The server is for one local user. No production authentication is included. Leave RECALL_MCP and RECALL_REST unset. Run IDs are stored in URL fragments and state persists in recall.db.

## Two things to try

* Follow A1, B1 and C1 in the recorded ledger. The same day-24 promise leads to three outcomes. November 30 purchases retain v1. December 2 purchases fall under v2. An already paid exception goes to review without a duplicate payment or a clawback.
* In the separate sandbox, run Support, queue fulfillment, choose Correct open cases and attempt refunds. Inspect A17's block and B42's receipt. Approve the escalation and start a fresh worker. Compare a new run with Future promises only. The earlier promises survive. This smaller scenario uses different IDs and a local artifact adapter, with a warranty control. It does not write new Cloud evidence.

## Evidence and architecture

The writer placed an approved synthetic R4 correction in one Meko conversation. A separate worker called context_search, verified the exact returned text against a local approval hash and applied that text to the sandbox. A third process resumed uploading the 30 traces to the reader conversation after a metadata type error. Subsequent authenticated conversation_get calls returned one writer turn and 30 exact decision matches. See LIVE-PROOF.md for recovery and limits. No further Cloud run is needed. The original key was revoked.

The bundled live-proof folder contains the recorded run, local ledger, sanitized call log and the readback summary. Response hashes are client observations. They do not substitute for provider signatures. The scenario uses deterministic rules and synthetic orders. Meko supplies shared conversation context. The application supplies approval, entitlement classification and execution checks. The live run used one retrieval for the batch and a local cache for repeated inputs. There were no language-model calls. No claims of token savings, production performance or autonomous training.

The six-click local demo uses a SQLite BEGIN IMMEDIATE transaction over run state, authorization revision, hold, request replay record and mock payment. Unique run/ticket and run/request constraints prevent duplicates. Dispatch is stage-gated. The race test exercises this demo, not a remote processor. The 30-ticket audit is a sequential batch over the same gate with a fixture-specific date parser. Review means a durable disposition, without an external case management integration.

## Reproduction

The complete reproducible source and evidence are also bundled in `RECALL-source.zip`; extract it into an empty folder. The public repository contains the interactive entry points and source.

Read CHECKLIST.md and TEST-REPORT.md. Run `python build_demo.py --check` to verify the archived files and UI, or `python build_demo.py` to regenerate the page from view.html, tour.py and the frozen records. The local suite and interactive demo need no paid service. START.md explains the optional integration code. The submission text is in SUBMISSION.md.

The screen captures in media use WeasyPrint screen rendering of the real HTML. The video uses the rendered replay states, with motion, captions, English AI narration, original instrumental score and subtle UI effects. It is an edited walkthrough rather than a real-time recording of the Cloud session. capture.py, record.py and film.py are optional production scripts using WeasyPrint, PyMuPDF, Pillow, DejaVu Sans and FFmpeg on Linux. The player does not need these tools.
