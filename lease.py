"""Decision lease: version, claim, and the pull-request comment."""

from copy import deepcopy
from datetime import datetime, timedelta, timezone

LEASE_HOURS = 72


def new_store():
    return {"versions": [], "claim": None, "comments": []}


def open_version(store, snapshot):
    current = store["versions"][-1] if store["versions"] else None
    if current is None:
        version = {
            "id": snapshot["id"],
            "inn": deepcopy(snapshot["inn"]),
            "out": deepcopy(snapshot["out"]),
        }
        store["versions"].append(version)
        return version

    if _same_membership(current, snapshot):
        current["inn"] = deepcopy(snapshot["inn"])
        current["out"] = deepcopy(snapshot["out"])
        return current

    version = {
        "id": _next_id(current["id"]),
        "inn": deepcopy(snapshot["inn"]),
        "out": deepcopy(snapshot["out"]),
    }
    store["versions"].append(version)
    _record_comments(store, current, version)
    return version


def claim(store, decision_id, repo, now=None):
    now = now or datetime.now(timezone.utc)
    existing = store["claim"]
    if existing is not None and existing["expires_at"] <= now:
        store["claim"] = None
        existing = None

    if existing is None:
        current = store["versions"][-1]
        store["claim"] = {
            "decision_id": decision_id,
            "version_id": current["id"],
            "holders": [{"repo": repo, "pr": None}],
            "expires_at": now + timedelta(hours=LEASE_HOURS),
        }
    return as_mcp(store, repo)


def attach_pr(store, decision_id, repo, pr):
    holder = next(h for h in store["claim"]["holders"] if h["repo"] == repo)
    holder["pr"] = pr


def release(store, decision_id, repo):
    claim = store["claim"]
    claim["holders"] = [h for h in claim["holders"] if h["repo"] != repo]
    if not claim["holders"]:
        store["claim"] = None


def on_merge(cited, current):
    return {"closes_bet": cited is not None and cited == current}


def as_mcp(store, repo):
    current = store["versions"][-1]
    claim = store["claim"]
    held = _version(store, claim["version_id"])
    stale = current["id"] != claim["version_id"]
    delta = _entered(held, current)
    holder = next((h for h in claim["holders"] if h["repo"] == repo), None)

    if holder is None:
        lead = claim["holders"][0]
        return {
            "decision": current["id"],
            "claim": {
                "status": "refused",
                "held_by": {
                    "repo": lead["repo"],
                    "pr": lead["pr"],
                    "version": claim["version_id"],
                },
                "held_version_stale": stale,
            },
            "delta": deepcopy(delta),
        }

    payload = {
        "decision": claim["version_id"],
        "claim": {"status": "granted", "repo": repo, "pr": holder["pr"]},
        "cite": claim["version_id"],
        "in": deepcopy(held["inn"]),
        "out": deepcopy(held["out"]),
    }
    if stale:
        payload["delta"] = deepcopy(delta)
    return payload


def render_comment(previous_id, current_id, cited_id, entered):
    decision = current_id.split("@")[0]
    lines = [
        f"Scope changed on {decision}: {_short(previous_id)} → {_short(current_id)}",
        "",
        "Pulled into this release:",
    ]
    for line in entered:
        lines.append(
            f"- {line['title']} — ${line['arr']:,} — {line['account']} — {line['evidence']}"
        )
    lines.append("")
    lines.append(f"This pull request cites {cited_id}. {current_id} is current.")
    lines.append(f"Shipping {_short(cited_id)} leaves the bet open.")
    return "\n".join(lines) + "\n"


def _record_comments(store, previous, current):
    claim = store["claim"]
    if claim is None:
        return
    body = render_comment(
        previous["id"], current["id"], claim["version_id"], _entered(previous, current)
    )
    for holder in claim["holders"]:
        if holder["pr"] is not None:
            store["comments"].append(
                {"repo": holder["repo"], "pr": holder["pr"], "body": body}
            )


def _same_membership(current, snapshot):
    return _ids(current["inn"]) == _ids(snapshot["inn"]) and _ids(current["out"]) == _ids(
        snapshot["out"]
    )


def _ids(lines):
    return {line["id"] for line in lines}


def _entered(previous, current):
    prev_ids = _ids(previous["inn"])
    return [line for line in current["inn"] if line["id"] not in prev_ids]


def _version(store, version_id):
    return next(version for version in store["versions"] if version["id"] == version_id)


def _next_id(version_id):
    decision, label = version_id.split("@")
    return f"{decision}@v{int(label[1:]) + 1}"


def _short(version_id):
    return version_id.split("@")[1]
