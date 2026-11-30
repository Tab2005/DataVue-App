"""自訂報告：依 paging.next 翻頁抓完所有列。"""
from unittest.mock import MagicMock

import pytest

from modules.fb_ads import analytics_service


def _resp(payload):
    r = MagicMock()
    r.json.return_value = payload
    return r


class _PagedClient:
    """第一次呼叫回第一頁；之後依 next URL 回對應頁。"""

    def __init__(self, first, pages=None):
        self.first, self.pages, self.calls = first, pages or {}, []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def get(self, url, headers=None, params=None):
        self.calls.append(url)
        if url in self.pages:
            return _resp(self.pages[url])
        if url.endswith(("/campaigns", "/adsets", "/ads")):
            return _resp({"data": []})  # 狀態查詢（ad_meta），與本測試無關
        return _resp(self.first)


@pytest.fixture
def install(monkeypatch):
    monkeypatch.setattr(analytics_service, "get_analytics_cache", lambda *a, **k: None)
    monkeypatch.setattr(analytics_service, "set_analytics_cache", lambda *a, **k: None)
    monkeypatch.setattr(analytics_service, "get_headers", lambda *a, **k: {"Authorization": "Bearer x"})

    def _install(client):
        monkeypatch.setattr(analytics_service.httpx, "AsyncClient", lambda *a, **k: client)
        return client
    return _install


def _row(cid, spend="10", impressions="100", **extra):
    return {"campaign_id": cid, "campaign_name": cid, "spend": spend, "impressions": impressions, **extra}


async def _report(fields):
    return await analytics_service.get_custom_report(
        "act_1", "u", "2026-11-01", "2026-11-29", level="campaign", custom_fields=fields,
    )


@pytest.mark.unit
class TestPaging:
    async def test_follows_next_pages(self, install):
        client = install(_PagedClient(
            {"data": [_row("c1")], "paging": {"next": "https://graph/p2"}},
            {"https://graph/p2": {"data": [_row("c2")], "paging": {"next": "https://graph/p3"}},
             "https://graph/p3": {"data": [_row("c3")]}},
        ))
        rows = await _report("spend,impressions")
        assert [r["id"] for r in rows] == ["c1", "c2", "c3"]
        assert client.calls[-2:] == ["https://graph/p2", "https://graph/p3"]

    async def test_error_on_later_page_returns_none(self, install):
        install(_PagedClient(
            {"data": [_row("c1")], "paging": {"next": "https://graph/p2"}},
            {"https://graph/p2": {"error": {"message": "boom"}}},
        ))
        assert await _report("spend,impressions") is None
