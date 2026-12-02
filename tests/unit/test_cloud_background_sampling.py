"""Cloud cover is sampled by the background capture thread, not only when a viewer polls the telemetry.

mini-PC, 2026-12-02: 8 samples in 24 h, none between 06:33 and 19:20, because `_sky_stats` ran only inside
`get_telemetry`. The history chart showed "No samples" and the state never moved while nobody had the page open.
"""
import numpy as np

from src.api.service import AllSkyService


def _service(monkeypatch):
    import src.api.service as svc_mod
    import src.calibration.auto_exposure as ae_mod

    AllSkyService.reset_instance()
    svc = AllSkyService.get_instance()
    calls = []

    def fake(frame, exp, gain, sun, roi, reference, sky_polygons=None, star_ref=None, circle=None, day_abs=True):
        calls.append(sun)
        return {"star_count": 0, "cloud_cover_pct": 100.0, "status": "overcast", "method": "day", "confidence": 0.75}

    monkeypatch.setattr(svc_mod, "analyze_cloud_cover", fake)
    monkeypatch.setattr(svc, "camera_is_simulator", lambda: False)
    monkeypatch.setattr(ae_mod, "calculate_solar_elevation", lambda lat, lon, dt=None: 40.0)
    return svc, calls


def test_background_sample_records_history_without_a_viewer(monkeypatch):
    svc, calls = _service(monkeypatch)
    frame = np.zeros((100, 100, 3), np.uint8)
    svc._background_sky_sample(frame, {"actual_exposure_s": 0.01, "gain_db": 0.0})
    assert len(calls) == 1
    pts = svc.get_cloud_history(hours=1)["points"]
    assert [p["cc"] for p in pts] == [100.0]
    # the next background frames inside analysis_interval_s reuse the sample (cheap cache check, no second row)
    svc._background_sky_sample(frame, {})
    svc._background_sky_sample(frame, {})
    assert len(calls) == 1 and len(svc.get_cloud_history(hours=1)["points"]) == 1
    # a viewer polling the telemetry right after shares the same sample instead of taking another
    svc._sky_stats(frame, is_pytest=False)
    assert len(calls) == 1
    AllSkyService.reset_instance()


def test_background_sample_ignores_a_missing_frame(monkeypatch):
    svc, calls = _service(monkeypatch)
    svc._background_sky_sample(None, {})
    assert not calls
    AllSkyService.reset_instance()


def test_capture_worker_feeds_every_frame_to_the_sky_sampler(monkeypatch):
    svc, _ = _service(monkeypatch)
    frame = np.zeros((10, 10, 3), np.uint8)
    seen = []

    def capture():
        svc._retention_stop.set()  # one pass, then the worker leaves its loop
        return frame, {"actual_exposure_s": 0.5}

    monkeypatch.setattr(svc, "capture_frame", capture)
    monkeypatch.setattr(svc, "_background_sky_sample", lambda f, m: seen.append((f, m)))
    svc._background_capture_worker()
    assert len(seen) == 1 and seen[0][0] is frame and seen[0][1] == {"actual_exposure_s": 0.5}
    svc._retention_stop.clear()
    AllSkyService.reset_instance()
