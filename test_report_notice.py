"""Public rendering-only cadence clarification; no service or network calls."""
import json
from datetime import UTC, datetime, timedelta

import pytest

import streamlit_app as renderer


@pytest.mark.parametrize("page", ["home", "team", "desk", "processes"])
@pytest.mark.parametrize("age,expected", [(600, "current"), (601, "stale"), (None, "unverified")])
def test_notice_preserves_observation_and_operational_freshness(page, age, expected):
    observed = datetime(2026, 10, 30, 23, tzinfo=UTC)
    receipt = None if age is None else {"checked_at": observed.isoformat(), "state": "stopped", "health": "attention"}
    original = renderer.build_public_snapshot(receipt, now=observed)
    snapshot = renderer.refresh_public_snapshot(original, now=observed + timedelta(seconds=age or 0))
    document = renderer.render_document(snapshot, page=page)
    assert 'id="reporting-cadence"' in document
    assert "Public reports are scheduled hourly." in document
    assert "Operational status can become stale between reports." in document
    assert "REPORT AS OF" in document
    assert document.index('id="reporting-cadence"') < document.index('id="offline-warning"')
    received = json.loads(document.split("window.BLITZWERK_DATA=", 1)[1].split(";</script>", 1)[0])
    assert received == snapshot
    assert received["snapshot_at"] == original["snapshot_at"]
    assert received["freshness"] == expected
    if age == 601:
        assert received["desk_state"] == "status delayed"


def test_status_check_separates_stopped_observation_from_later_feed_check():
    observed = datetime(2026, 12, 30, 5, 0, 3, tzinfo=UTC)
    receipt = {"checked_at": observed.isoformat(), "state": "stopped", "health": "attention"}
    raw = json.dumps(renderer.build_public_snapshot(receipt, now=observed)).encode()
    cache = {}
    def check(now, missing=False):
        def fetch(url):
            if missing and url != renderer.STATUS_LATEST_URL:
                raise OSError("slot missing")
            return raw
        snapshot, status = renderer.load_public_snapshot(
            renderer.STATUS_LATEST_URL, url_template=renderer.STATUS_URL_TEMPLATE,
            now=now, cache=cache, fetch=fetch)
        return renderer.operating_notice(snapshot, status, cache, checked=now)
    title, details = check(observed + timedelta(seconds=20))
    assert "Stopped for review" in title and "23:00:03" in details
    title, details = check(observed + timedelta(seconds=601))
    assert "expired" in title and "unknown" in title
    assert "stopped for review" in details and "23:10:04" in details
    title, details = check(observed + timedelta(hours=10), missing=True)
    assert "unavailable" in title and "unknown" in title
    assert "Dec 29" in details and "Dec 30" in details and "stopped for review" in details
    assert "23:00:03" in details and "09:00:03" in details
    assert cache['snapshot']['snapshot_at']==observed.isoformat()


def test_unverified_status_does_not_display_an_operating_claim():
    now=datetime(2026,12,30,13,tzinfo=UTC)
    snapshot=renderer.build_public_snapshot(None,now=now)
    title, details=renderer.operating_notice(snapshot,'remote_unavailable_last_verified',{},checked=now)
    assert "unknown" in title and "No verified" in details
