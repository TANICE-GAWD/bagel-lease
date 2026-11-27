# Bagel AI and the decision lease

## What the startup does

Bagel AI ([bagel.ai](https://bagel.ai)) is a B2B product-intelligence company. The legal entity is Bagel Technologies Inc. It was founded in 2022 by Ohad Biron (CEO), Yuval Nachman (CPO), and Itai Danino (CTO). The team is about 30 people, mostly in Israel, with a presence in San Francisco.

The product is a company-specific “product brain.” It reads the places customers already talk: sales calls, support tickets, CRM notes, and chat. It ties each request to an account and a dollar amount, then ranks what is worth building. Coding agents such as Cursor, Claude Code, and Codex pull that ranked decision through Bagel’s MCP server before they write code. After a feature ships, Bagel checks whether it moved the metric the decision was ranked on, for the accounts that asked.

They sell this to product, engineering, and go-to-market teams at other software companies. Public list price starts around $24,000 a year. Named customers include HoneyBook, Tipalti, Gong, Zencity, and Hivebrite. The founders have also said Gong, Freshworks, 8x8, and Insider use it.

Disclosed funding is about $6.7 million: a $1.2 million pre-seed in 2023 and a $5.5 million seed in April 2025, led by at.inc/. Israel’s startup database also records a Series A on June 29, 2026, with the amount undisclosed.

Their published loop has seven steps:

1. Pick up each request and tie it to the account.
2. Rank it by a KPI such as ARR or churn risk.
3. Validate it against the evidence.
4. Hand the scoped decision to a coding agent through MCP.
5. The agent builds it.
6. A person reviews and ships it.
7. Bagel measures the result against the accounts that asked.

The current MCP is a pull. An agent asks a question, and Bagel returns a snapshot: topics, customer counts, ARR, and links back to the calls and tickets. Their own SAML example shows the shape of that answer. One question comes back as three bets: Okta and Entra ID at $1.6 million, SCIM provisioning at $540,000, and “SSO for every admin” at $260,000. The agent writes a spec that does Okta and Entra first and leaves SCIM for later. Then the session ends.

## The idea: a decision lease

A decision lease keeps that answer alive until the code merges.

Today the handoff is a document. It is correct at the moment the agent asks, and stale the moment anything changes. A second agent in another repo can ask the same question and start the work that was explicitly deferred. A new sales call can move a $540,000 account into the current release, and the open pull request still says “phase 2.” The post-launch score then grades whatever shipped, including work built against a decision that was already out of date.

A lease is the same decision, plus four fields the agent has to hold:

- **Version.** `dec_1842@v3`. The scope is explicit. Okta and Entra are in. SCIM is out. Each line cites the account and the call or ticket it came from.
- **Claim.** This repo holds the build. The next agent that asks gets “already claimed, pull request #441, version 3,” instead of a second spec.
- **Expiry.** The lease lasts a set number of hours, or ends sooner if the evidence moves. A new call that pulls SCIM into this release bumps the decision to v4 and comments on the open pull request: scope changed, and which account and dollars caused it.
- **Cite on merge.** The outcome counts only if the merged pull request cites the version that was current at merge. Shipping v3 after v4 existed does not close the bet.

The first version comments on the pull request. It does not block the merge. A required check is a later switch, after a VP of Engineering trusts the warnings.

## Why this follows their roadmap

In July 2026 they launched Everything AI: find the opportunity, validate it, hand it to an agent through MCP. That made Bagel the thing an agent calls before it writes code. Their October 2026 writing is about what happens next: agents produce a lot of code, and teams spend time cleaning up after them.

The lease is the missing object between step 4 (hand off) and step 7 (measure). It uses the cluster, the revenue weight, the evidence links, and the MCP server they already run. The new piece is ownership of the decision while the branch is open.

For a buyer running more than one coding agent, the question after the pilot is who is allowed to act on a multi-million-dollar decision, and what happens when a call changes that decision before merge. A query tool is easy to stop using. A lease is the record of work in flight.

## What a first version looks like

Replay two days of evidence they already have. Show one decision changing under an open pull request. Show a second agent refused a duplicate claim. No new workflow for the buyer. One mocked MCP response and one pull-request comment are enough to see whether the founders want it.