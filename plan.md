# Build plan

A local replay of the SAML decision from `explain.md`. One command writes the two artifacts the founders need to see: the MCP responses, and the comment on the open pull request.

The lease sits on a decision Bagel has already ranked. This build does not rank requests, does not post to GitHub, and does not run a live MCP server. The MCP payload is the JSON an agent would get back. The comment is the markdown a GitHub app would post.

## Assumptions

- The story starts at `dec_1842@v3`. Versions before v3 are out of the fixture. The replay only has to show v3 being claimed and then superseded by v4.
- A version is the in-set and the out-set. Membership is by line id (`okta-entra`, `scim`, `sso-every-admin`). Dollars can change without a new version.
- One open claim per decision. The claim is a list of holders, each a repo plus an optional pull request. A second agent that asks for a fresh spec is refused. A repo already on the claim can ask again and gets the claim it holds, plus the delta if the version moved.
- The cite string is part of the MCP response. The agent puts it on the pull request it already opens. Nothing new for the buyer to click.
- Account names and evidence ids below are fixture data. The public SAML example gives the three bets and the dollars, not the accounts.
- The lease window is 72 hours from claim. The replay stays inside that window. The timeout is covered by a test, not by the demo scene.
- Closing a pull request without merging drops that holder. With no holders left, the next agent can claim.

## Objects

One module, `lease.py`. In-memory dict. No database.

A line is `{id, title, arr, account, evidence}`.

A version is `{id: "dec_1842@v3", inn: [line], out: [line]}`. `inn` because `in` is a Python keyword.

A claim is `{decision_id, version_id, holders: [{repo, pr}], expires_at}`. `pr` is null until the agent attaches the pull request it opened.

A store is `{versions: [], claim: Claim | None, comments: []}`.

## Rules

`open_version(store, snapshot)`

- No current version: seed it at the label in the snapshot (`dec_1842@v3`).
- Same line ids in `inn` and `out` as the current version: write the new dollars onto the current version and return it. No comment.
- Any line id entered or left `inn`: append the next version (`dec_1842@v4`) and record a comment for each holder that has a pull request.

`claim(store, decision_id, repo)`

- No open claim, or the claim is past `expires_at`: open one on the current version and grant.
- `repo` is already a holder: return that claim. If the current version is newer than the claimed version, include the delta.
- Otherwise refuse. The payload names the holding repo, the pull request, the version they hold, the current version, and the lines that entered since the held version.

`attach_pr(store, decision_id, repo, pr)`

- Set `pr` on that holder. The cite is the version on the claim, which is the version at grant time, not whatever is current now.

`release(store, decision_id, repo)`

- Drop that holder. No holders left means `claim` is cleared.

`on_merge(cited, current)`

- `cited == current`: the bet closes.
- `cited` is an older version, or missing: the bet stays open.

Delta is the line ids in current `inn` that were not in the held version's `inn`. The refusal and the comment both use that set, with title, ARR, account, and evidence id.

## Comment

Rendered only when membership changes, and only for holders that already have a pull request number.

```
Scope changed on dec_1842: v3 → v4

Pulled into this release:
- SCIM provisioning — $540,000 — Northstar — call_2402

This pull request cites dec_1842@v3. dec_1842@v4 is current.
Shipping v3 leaves the bet open.
```

## Fixture

`fixtures/saml.json` is the whole story. The replay does not compute a ranking.

Seed, labeled v3:

| id | title | ARR | account | evidence | set |
| --- | --- | --- | --- | --- | --- |
| okta-entra | Okta and Entra ID | 1600000 | Brightline | call_2201 | in |
| scim | SCIM provisioning | 540000 | Northstar | call_2288 | out |
| sso-every-admin | SSO for every admin | 260000 | Kepler | ticket_918 | out |

Then three events, in order:

1. Agent A in `acme/app` claims and attaches pull request 441. Cite is `dec_1842@v3`.
2. Brightline expansion, `call_2310`, moves Okta ARR from 1600000 to 1680000. Same membership. Version stays v3. No comment.
3. Northstar, `call_2402`, moves `scim` from out to in at 540000. Version becomes v4. Comment goes on pull request 441.
4. Agent B in `acme/mobile` calls `claim`. Refused. Held by `acme/app` pull request 441 on v3. Current is v4. Delta is SCIM, Northstar, $540,000, `call_2402`.

## MCP files the replay writes

`out/mcp_agent_a.json` — grant:

```json
{
  "decision": "dec_1842@v3",
  "claim": { "status": "granted", "repo": "acme/app", "pr": 441 },
  "cite": "dec_1842@v3",
  "in": [{ "id": "okta-entra", "title": "Okta and Entra ID", "arr": 1600000, "account": "Brightline", "evidence": "call_2201" }],
  "out": [
    { "id": "scim", "title": "SCIM provisioning", "arr": 540000, "account": "Northstar", "evidence": "call_2288" },
    { "id": "sso-every-admin", "title": "SSO for every admin", "arr": 260000, "account": "Kepler", "evidence": "ticket_918" }
  ]
}
```

`out/mcp_agent_b.json` — refusal after v4:

```json
{
  "decision": "dec_1842@v4",
  "claim": {
    "status": "refused",
    "held_by": { "repo": "acme/app", "pr": 441, "version": "dec_1842@v3" },
    "held_version_stale": true
  },
  "delta": [
    { "id": "scim", "title": "SCIM provisioning", "arr": 540000, "account": "Northstar", "evidence": "call_2402" }
  ]
}
```

`out/pr_comment.md` — the comment above, exactly.

Agent A's file is written after `attach_pr`, so `pr` is 441 and the dollars are still the v3 dollars. The Okta expansion happens after that and does not rewrite the file. Agent B's file is the last call.

## Tests

`tests/test_lease.py`. Pytest. One behavior each.

- Dollar change on an existing line keeps the version id.
- Moving `scim` into `inn` mints `dec_1842@v4`.
- Second repo, while a claim is open, is refused.
- The refusal after a bump has `held_version_stale` true and the SCIM line as the delta.
- A repo that already holds the claim is granted again, not refused.
- `release` then `claim` from a new repo is granted.
- A claim whose `expires_at` is in the past is replaced by the next `claim`.
- `on_merge("dec_1842@v4", "dec_1842@v4")` closes the bet.
- `on_merge("dec_1842@v3", "dec_1842@v4")` leaves it open.
- `on_merge(None, "dec_1842@v4")` leaves it open.
- The comment body matches `out/pr_comment.md` for the SCIM bump, and the dollar-only event produces no comment.

## Layout

```
lease.py              # store, the five functions, comment text, MCP dicts
replay.py             # read fixtures/saml.json, write out/
fixtures/saml.json
tests/test_lease.py
out/                  # generated, gitignored
.gitignore
```

Stdlib plus pytest. No package layout until a second module is actually needed.

## Order

1. `lease.py` with the five functions and the comment renderer. Verify: the eleven tests pass.
2. `fixtures/saml.json` and `replay.py`. Verify: `python replay.py` writes the three files, and a fresh pytest run still passes.
3. Diff the written files against the JSON and the comment in this plan. They match, or the plan gets corrected before calling the build done.

## Done

`python replay.py` then `pytest` exits clean, and the three files show this sequence: Agent A holds v3 on pull request 441, Okta dollars move without a new version, SCIM entering the release comments on 441, Agent B is refused against a stale v3 while v4 is current.

## After this, only if the replay is right

- A stdio MCP server with one tool, `get_decision`, that calls `claim` and returns the same JSON.
- A GitHub comment poster that sends `pr_comment.md` at the pull request on the claim.
- A required check that fails the merge when the cite is missing or older than current. That stays off until someone asks for it.
