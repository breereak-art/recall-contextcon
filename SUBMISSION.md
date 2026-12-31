# RECALL — Show Your Work
**Draft for ContextCon Challenge 07 · Best Auditability**

## Short pitch

A support agent promised a refund on day 24. Fulfillment queued it. Then a corrected policy arrived. Which orders should still be paid? RECALL traces the promise, applies the rule that covers each purchase and stops stale work before a payment is recorded. A reviewer can inspect the exchange, policy, action and receipt together.

## Technical submission

A writer recorded the approved correction in Meko Cloud. A separate process retrieved the exact clause through context_search and verified it against an approval hash. A deterministic policy check used the order date and settlement state to choose payment, pause, review or no change. A SQLite action gate checks the queued revision and holds before recording a simulated payment.

The run handled 30 synthetic tickets. Six pending payouts stopped, six settled exceptions went to review and 18 unaffected cases kept their intended disposition. Trace upload recovered from a metadata schema error without rerunning payments. Meko conversation_get subsequently returned the original approval and all 30 matching decision payloads with zero duplicates. The offline report links each decision to its evidence.

In a local control with perfect fresh context but no revalidation, six stale payments still went through. This is an architectural comparison of rule-based executors. It does not measure Meko quality, language model performance or money saved.

## Business hypothesis

The first buyers to interview are e-commerce operations and CX leads who coordinate support tools, storefront policies and fulfillment queues. Shopify already preserves earlier orders when return rules change. Gorgias has separate controls for specific AI refund actions. The question is whether teams need one reviewable record across those boundaries when queued work outlives a correction.

Start with a read-only pilot on anonymized order history. Compare affected-case precision, missed exceptions, unnecessary holds and reviewer time against the team's current workflow. Seek approval for a limited action gate only after the team validates the findings. Pricing, willingness to pay and customer demand remain untested.

[Shopify return rules](https://help.shopify.com/en/manual/fulfillment/managing-orders/returns/return-rules) · [Gorgias refund controls](https://docs.gorgias.com/en-US/set-refund-caps-and-reasons-for-shopify-9404746)
