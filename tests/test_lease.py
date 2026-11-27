from datetime import datetime, timedelta, timezone

from lease import attach_pr, claim, new_store, on_merge, open_version, release

OKTA = {
    "id": "okta-entra",
    "title": "Okta and Entra ID",
    "arr": 1600000,
    "account": "Brightline",
    "evidence": "call_2201",
}
SCIM = {
    "id": "scim",
    "title": "SCIM provisioning",
    "arr": 540000,
    "account": "Northstar",
    "evidence": "call_2288",
}
SCIM_IN = {
    "id": "scim",
    "title": "SCIM provisioning",
    "arr": 540000,
    "account": "Northstar",
    "evidence": "call_2402",
}
SSO = {
    "id": "sso-every-admin",
    "title": "SSO for every admin",
    "arr": 260000,
    "account": "Kepler",
    "evidence": "ticket_918",
}

COMMENT = """\
Scope changed on dec_1842: v3 → v4

Pulled into this release:
- SCIM provisioning — $540,000 — Northstar — call_2402

This pull request cites dec_1842@v3. dec_1842@v4 is current.
Shipping v3 leaves the bet open.
"""


def _seed():
    store = new_store()
    open_version(store, {"id": "dec_1842@v3", "inn": [OKTA], "out": [SCIM, SSO]})
    return store


def test_dollar_change_keeps_the_version():
    store = _seed()
    okta = dict(OKTA, arr=1680000, evidence="call_2310")
    version = open_version(store, {"inn": [okta], "out": [SCIM, SSO]})
    assert version["id"] == "dec_1842@v3"
    assert version["inn"][0]["arr"] == 1680000
    assert len(store["versions"]) == 1
    assert store["comments"] == []


def test_membership_change_mints_the_next_version():
    store = _seed()
    version = open_version(store, {"inn": [OKTA, SCIM_IN], "out": [SSO]})
    assert version["id"] == "dec_1842@v4"


def test_second_repo_is_refused():
    store = _seed()
    claim(store, "dec_1842", "acme/app")
    result = claim(store, "dec_1842", "acme/mobile")
    assert result["claim"]["status"] == "refused"
    assert len(store["claim"]["holders"]) == 1


def test_refusal_after_bump_names_the_stale_version_and_the_delta():
    store = _seed()
    claim(store, "dec_1842", "acme/app")
    attach_pr(store, "dec_1842", "acme/app", 441)
    open_version(store, {"inn": [OKTA, SCIM_IN], "out": [SSO]})
    result = claim(store, "dec_1842", "acme/mobile")
    assert result["claim"]["held_version_stale"] is True
    assert result["claim"]["held_by"] == {
        "repo": "acme/app",
        "pr": 441,
        "version": "dec_1842@v3",
    }
    assert result["delta"] == [SCIM_IN]
    assert result["decision"] == "dec_1842@v4"


def test_holding_repo_is_granted_again():
    store = _seed()
    claim(store, "dec_1842", "acme/app")
    again = claim(store, "dec_1842", "acme/app")
    assert again["claim"]["status"] == "granted"
    assert len(store["claim"]["holders"]) == 1


def test_release_lets_the_next_repo_claim():
    store = _seed()
    claim(store, "dec_1842", "acme/app")
    release(store, "dec_1842", "acme/app")
    result = claim(store, "dec_1842", "acme/mobile")
    assert result["claim"]["status"] == "granted"
    assert result["claim"]["repo"] == "acme/mobile"


def test_expired_claim_is_replaced():
    store = _seed()
    opened = datetime(2026, 11, 26, tzinfo=timezone.utc)
    claim(store, "dec_1842", "acme/app", now=opened)
    result = claim(
        store, "dec_1842", "acme/mobile", now=opened + timedelta(hours=73)
    )
    assert result["claim"]["status"] == "granted"
    assert result["claim"]["repo"] == "acme/mobile"
    assert store["claim"]["holders"] == [{"repo": "acme/mobile", "pr": None}]


def test_cite_of_the_current_version_closes_the_bet():
    assert on_merge("dec_1842@v4", "dec_1842@v4") == {"closes_bet": True}


def test_cite_of_an_older_version_leaves_the_bet_open():
    assert on_merge("dec_1842@v3", "dec_1842@v4") == {"closes_bet": False}


def test_missing_cite_leaves_the_bet_open():
    assert on_merge(None, "dec_1842@v4") == {"closes_bet": False}


def test_scope_bump_comments_and_dollar_change_does_not():
    store = _seed()
    claim(store, "dec_1842", "acme/app")
    attach_pr(store, "dec_1842", "acme/app", 441)
    okta = dict(OKTA, arr=1680000, evidence="call_2310")
    open_version(store, {"inn": [okta], "out": [SCIM, SSO]})
    assert store["comments"] == []
    open_version(store, {"inn": [okta, SCIM_IN], "out": [SSO]})
    assert store["comments"][0]["body"] == COMMENT
    assert store["comments"][0]["pr"] == 441
