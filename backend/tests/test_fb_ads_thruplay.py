"""ThruPlay 改用正確欄位（video_thruplay_watched_actions，而非 3 秒觀看）。"""
import pytest

from modules.fb_ads.analytics_service import _process_flat_row
from modules.fb_ads.metrics_registry import build_fb_fields


def _row(**extra):
    row = {"spend": "1000", "impressions": "10000"}
    row.update(extra)
    return row


@pytest.mark.unit
class TestThruPlay:
    def test_thruplay_uses_thruplay_field_not_3s_video_view(self):
        flat = _process_flat_row(_row(
            actions=[{"action_type": "video_view", "value": "900"}],
            video_thruplay_watched_actions=[{"action_type": "video_view", "value": "400"}],
        ), "campaign", {})
        assert flat["video_views"] == 900
        assert flat["video_thruplay"] == 400
        assert flat["cost_per_thruplay"] == 2.5

    def test_missing_thruplay_is_zero(self):
        flat = _process_flat_row(_row(actions=[{"action_type": "video_view", "value": "900"}]), "campaign", {})
        assert flat["video_thruplay"] == 0
        assert flat["cost_per_thruplay"] == 0

    def test_registry_requests_thruplay_field(self):
        fields = build_fb_fields("cost_per_thruplay").split(",")
        assert "video_thruplay_watched_actions" in fields
        assert "spend" in fields
