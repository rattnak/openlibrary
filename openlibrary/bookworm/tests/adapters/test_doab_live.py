"""Live parse test for the DOAB adapter.

Opt-in only: skipped unless ``RUN_LIVE_FEED_TESTS=1`` (gate owned by
``openlibrary/bookworm/tests/conftest.py``), so normal runs and CI never touch
directory.doabooks.org.

The captured fixtures (``samples/doab/``) freeze DOAB's xoai layout at capture
time. This test fetches ONE real page of the Books set (a single request, not a
crawl) and checks the fields we import still come through, so a change on DOAB's
side fails here instead of a scheduled harvest quietly staging nothing.

Run it:

    RUN_LIVE_FEED_TESTS=1 pytest openlibrary/bookworm/tests/adapters/test_doab_live.py
"""

import pytest
import requests

from openlibrary.bookworm.adapters.doab import OAI_URL, list_records_url, parse_oai_page, to_import_record

_TIMEOUT = 60
_HEADERS = {"User-Agent": "OpenLibrary-FeedRegistry-LiveTest"}

# Captured at import, before the autouse ``no_requests`` fixture (openlibrary/conftest.py)
# patches it out, so this one opt-in test can restore real networking for itself.
_REAL_SESSION_REQUEST = requests.sessions.Session.request


@pytest.fixture
def allow_live_network(monkeypatch):
    monkeypatch.setattr("requests.sessions.Session.request", _REAL_SESSION_REQUEST)


@pytest.mark.live
def test_doab_live_first_page_still_parses_and_maps(allow_live_network):
    session = requests.Session()
    session.headers.update(_HEADERS)
    response = session.get(list_records_url(OAI_URL, None, None), timeout=_TIMEOUT)
    response.raise_for_status()

    page = parse_oai_page(response.content)

    assert page.resumption_token, "the Books set should span many pages"
    records = [r for record in page.records if (r := to_import_record(record))]
    assert len(records) >= len(page.records) // 2, "most books on a page should map"
    sample = records[0]
    assert sample["title"]
    assert sample["authors"]
    assert sample["identifiers"]["doab"][0].startswith("20.500.12854/")
    assert any("acquisitions" in record for record in records)
