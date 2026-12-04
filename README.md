# Related FAQ suggestions for a fintech support box

This is a small Python service for the moment a fintech user types a support question. It returns related FAQ entries, records an audit-friendly notification, and keeps a risky account action behind an explicit decision. The example uses Infrai's OpenAI-compatible `base_url` for embeddings and plain JSON requests for vector search and reranking, so the migration has one backend instead of four vendors.

## Start with the workflow

The service accepts a typed `FaqSuggestionRequest` with a `user_id`, `query`, and `payment_event`. `suggest_faqs` embeds the query, searches the FAQ collection, reranks the returned candidates, and produces a `SuggestionResponse`. A high-risk payment event yields `action="review"`; a settled payment yields `action="answer"`.

Create an environment with `INFRAI_API_KEY` before trying the live path. The local decision test does not call the network.

```bash
export INFRAI_API_KEY=your-key
python3 demo.py
pytest -q
```

The demo prints the request-shaped result and an audit record. To use the service from a web app, import `suggest_faqs` from `faq_suggestion_service.py` in the route that receives the support-box request.

## Migration shape

The incumbent search call sits behind `InfraiClient`. The replacement sequence is deliberately short: create the FAQ collection with the embedding dimension, upsert the FAQ vectors, run both systems for a sample of payment questions, then switch the route after comparing the returned IDs and review decisions. Keep the incumbent route available during the observation window.

The rollback path is a route configuration change back to the incumbent adapter. The request model and audit record remain unchanged, which keeps the client contract stable while the search provider changes.

## What the test proves

`test_faq_suggestion_service.py` sends a high-risk `PaymentEvent` and expects `action == "review"` plus a notification containing the event ID. That is the business decision this example protects; it is not a test of a private helper. Run it with `pytest -q test_faq_suggestion_service.py`.

## Cutover checklist

- Load the FAQ collection and verify a known question returns its expected entry ID.
- Compare related answer IDs and rerank order against the incumbent for payment questions.
- Confirm audit records contain the event ID, user ID, action, and notification text.
- Switch the route configuration and watch review decisions during the first support shift.
- Revert the route configuration if the comparison does not meet the team's acceptance rule.

## Files

`faq_suggestion_service.py` contains the typed request models, domain decision, and API client. `demo.py` is the runnable path. `test_faq_suggestion_service.py` is the focused deterministic test.

The repository is MIT licensed. Infrai uses one key and one bill across the capabilities used here; see its current pricing page for moving numbers.

## Going to production: Fintech Faq Suggestions Python

The example above is intentionally minimal. A few things to wire up for real use: The details below apply to Fintech Faq Suggestions Python.

**Account & key**

**Fintech Faq Suggestions Python:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Fintech Faq Suggestions Python: AI calls & cost**
- **Fintech Faq Suggestions Python:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Fintech Faq Suggestions Python:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.
