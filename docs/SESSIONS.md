# Session journals — `context_from_previous_sessions/`

Markdown journals written at the end of each build session (the project's continuity mechanism).
They are **historical narrative + decisions + gotchas**, not current spec — when they conflict with
the code, the code wins. Read them to understand *why* something is the way it is.

| File | Session | Date | Covers |
|------|---------|------|--------|
| `session-2-a2a-experience-delegation.md` | 2 | Apr 8–9 2026 | A2A delegation to the tourism specialist; mixed product+experience rendering; the proxy + `tourism-curator` registration |
| `session-3-comparison-preferences.md` | 3 | Apr 9 2026 | Product comparison overlay; `Preferences__c` CRM object + personalization |
| `session-3-full-summary.md` | 3 | Apr 9 2026 | Fuller session-3 writeup: comparison, preferences, product expansion to 77, and the switch to **LLM intent classification** (replacing regex) |
| `session-4-customer-care.md` | 4 | Apr 9 2026 | Customer-care flow: two-step `/api/customer-care` + `/api/create-case`, branded email, Heroku 30s-timeout split |
| `session-5-b2cc-integration.md` | 5 | Apr 21 2026 | B2C Commerce Cloud integration experiment (`scripts/b2cc_import.py`, WebDAV/XML import) |

> Note: there is no `session-6` journal in this snapshot. v6 (product deeplinking) is documented in
> the v6 git history and across `docs/BACKEND.md`, `docs/FRONTEND.md`, and `docs/SALESFORCE.md`.

## Version → session map
- **v2** ← session 2 (experiences / A2A)
- **v3** ← session 3 (comparison + preferences + LLM intent)
- **v4** ← session 4 (customer care)
- **v5** ← session 5 (B2CC experiment)
- **v6** ← deeplinking (this snapshot; `?product=<code>` auto-opens detail overlay)

## Open items / next steps (carried forward)
These were outstanding as of the latest sessions — verify against the org before assuming done:
- Commit the `topic_selector` AgentScript reasoning rule ("ALWAYS route — NEVER answer from memory
  or a previous tool result") to source control.
- Confirm the `MCP_Claude` External Client App callback URL in Setup, then record its credentials.
- Broaden the Case-Management subagent's classification description to cover damaged products,
  returns, and refunds (UI change handed to Xavier).
- If forking to v7: update the hardcoded `FRONTEND_BASE` in `MaisonBeaulieuProductDetail.cls` and
  the deeplink/base URLs, fork the Heroku app, and copy config vars (use
  `heroku config --json | python3 … shlex.quote`, **not** `heroku config -s`).

## How to keep this going
At the end of a working session, drop a new `session-N-*.md` here: what was built, what failed, key
learnings, infra state (URLs, config vars, IDs), and next steps. It's the safety net for the next
agent picking up the work.
