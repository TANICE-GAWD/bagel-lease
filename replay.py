"""Replay the SAML lease. Writes out/mcp_agent_a.json, out/mcp_agent_b.json, and out/pr_comment.md."""

import json
from pathlib import Path

from lease import as_mcp, attach_pr, claim, new_store, open_version

ROOT = Path(__file__).resolve().parent


def main():
    story = json.loads((ROOT / "fixtures" / "saml.json").read_text())
    store = new_store()
    open_version(store, story["seed"])
    out = ROOT / "out"
    out.mkdir(exist_ok=True)

    for event in story["events"]:
        kind = event["type"]
        if kind == "claim":
            payload = claim(store, story["decision_id"], event["repo"])
            if "write" in event:
                _write_json(out / event["write"], payload)
        elif kind == "attach_pr":
            attach_pr(store, story["decision_id"], event["repo"], event["pr"])
            if "write" in event:
                _write_json(out / event["write"], as_mcp(store, event["repo"]))
        elif kind == "snapshot":
            before = len(store["comments"])
            open_version(store, {"inn": event["inn"], "out": event["out"]})
            if "write_comment" in event:
                (out / event["write_comment"]).write_text(store["comments"][-1]["body"])
            elif len(store["comments"]) != before:
                raise SystemExit("snapshot changed membership and wrote a comment")
        else:
            raise SystemExit(f"unknown event {kind}")


def _write_json(path, payload):
    path.write_text(json.dumps(payload, indent=2) + "\n")


if __name__ == "__main__":
    main()
