"""A clear blue day sky with a haze ring around the sun is not cloud.

mini-PC (IMX335, wide fisheye), 2026-12-04: an almost clear sky read 45 % all afternoon. The whole value came from the
relative envelope map: its quadratic surface cannot follow the haze ring, so paler-but-still-blue sky was flagged.
"""
import cv2
import numpy as np

from src.analytics.cloud_cover import analyze_cloud_cover

H, W = 270, 480


def _hazy_sky(cloud: bool = False) -> np.ndarray:
    """Deep blue sky (B/R 2.0) with a paler but still blue ring (B/R 1.5); optionally a grey cloud bank (B/R 1.0)."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    ring = np.exp(-(((np.hypot(xx - 0.5 * W, yy - 0.5 * H) - 0.3 * H) / (0.1 * H)) ** 2))
    br = 2.0 - 0.5 * ring
    if cloud:
        br[:, : int(0.4 * W)] = 1.0
    r = np.full((H, W), 100.0, np.float32)
    img = np.stack([r * br, r * (1.0 + br) / 2.0, r], axis=-1)
    return np.clip(cv2.GaussianBlur(img, (0, 0), 1.0), 0, 255).astype(np.uint8)


def test_haze_ring_on_a_blue_sky_is_not_cloud():
    r = analyze_cloud_cover(_hazy_sky(), 0.001, 0.0, 40.0, count_stars=False)
    assert r["rule"] == "day" and r["blue_day"] > 0.95
    assert r["cloud_env_pct"] > 15, r  # the relative map alone still flags the ring
    assert r["cloud_cover_pct"] < 5, r


def test_grey_cloud_on_the_same_sky_still_counts():
    r = analyze_cloud_cover(_hazy_sky(cloud=True), 0.001, 0.0, 40.0, count_stars=False)
    assert 25 < r["cloud_cover_pct"] < 55, r
