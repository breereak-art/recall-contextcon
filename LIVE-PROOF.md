# RECALL live Meko verification — December 31, 2026

**Verified on Meko Cloud Free.** A dedicated private datapack received one synthetic policy-correction turn from one agent process and 30 synthetic decision turns from a distinct reader session. The reader found the exact correction through Meko `context_search`; its hash was checked before the local sandbox gate ran. A later authenticated `conversation_get` read verified all 30 exact decision payloads with zero duplicates, plus one writer turn. All seven local tests passed, including the 50 concurrency races. The temporary account-wide API key was revoked after the test; no API key is included here. No real customer data, payments or paid usage.

The reader initially hit an API schema mismatch: `metadata` must be a JSON **string**, not an object. That rejected first decision was confirmed absent remotely; `resume_trace.py` wrote the 30 records into the existing reader conversation without repeating the policy turn. The initial immediate readback was not complete, but a later readback returned exactly 30 records. The updated verifier now polls for eventual consistency; those updated retry controls were syntax/transport tested but have not been run again live (to avoid unnecessary writes). The live session used two distinct Python processes for writer and action gate, then a third for resuming trace upload. All action receipts originate from the reader gate, not the uploader.

## Evidence
- `live-proof/complete.json`: completed local consistency and remote record counts.
- `live-proof/remote-verification.json`: recorded exact-record match evidence; SHA-256 digests are local observations, not vendor signatures.
- `live-proof/audit.html`: 30 synthetic decisions with trace filtering and report.
- `live-proof/calls.jsonl`: MCP tool acknowledgements and timings, sanitized of credentials.
- `live-proof/ledger.db`: local simulated refund ledger (six previously settled refunds flagged, no new duplicate payment).

## Limits
This demonstrates Meko conversation-based context retrieval driving deterministic actions and remote trace persistence. It is not a live LLM benchmark, medical/customer production test, collective promotion claim, or a model-token-savings benchmark. No entry has been submitted. A new authorized free-tier credential is required to run another live test. Read `START.md` for setup; the earlier pending-status notes in the original docs describe the earlier release and are superseded by this document for this recorded run.
