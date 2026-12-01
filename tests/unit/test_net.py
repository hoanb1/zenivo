"""Shared outbound HTTP helpers."""
import pytest

from src import net


def test_error_message_drops_the_query_string(monkeypatch):
    """The query can carry an account key, and the message ends up in logs and status fields."""
    class Response:
        status = 403
        data = b""
        headers = {}

    class Pool:
        def request(self, *args, **kwargs):
            return Response()

    pytest.importorskip("urllib3")
    monkeypatch.setattr(net, "_get_pool", lambda: Pool())
    with pytest.raises(OSError) as err:
        net.pooled_get("https://example.org/feed?enc=SECRET-TOKEN&limit=1", {}, 1.0)
    assert str(err.value) == "HTTP Error 403 for https://example.org/feed"
