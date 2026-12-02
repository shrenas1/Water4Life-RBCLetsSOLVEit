import requests

from water4life import weather


class Resp:
    def __init__(self, n, fail=False):
        self.n, self.fail = n, fail

    def raise_for_status(self):
        if self.fail:
            raise requests.HTTPError("503")

    def json(self):
        return {"features": [{"properties": {"day": i}} for i in range(self.n)]}


class Session:
    def __init__(self, responses):
        self.responses, self.calls = list(responses), []

    def get(self, url, timeout, params):
        self.calls.append(params["offset"])
        return self.responses.pop(0)


def test_pages_until_short_page(tmp_path, monkeypatch):
    monkeypatch.setattr(weather, "PAGE", 3)
    s = Session([Resp(3), Resp(3), Resp(1)])
    assert weather.fetch_station("X", tmp_path, session=s, sleep=0) == ("X", 7)
    assert s.calls == [0, 3, 6]


def test_retries_then_succeeds(tmp_path):
    s = Session([Resp(0, fail=True), Resp(0, fail=True), Resp(2)])
    assert weather.fetch_station("Y", tmp_path, session=s, sleep=0) == ("Y", 2)


def test_gives_up_after_four_failures(tmp_path):
    s = Session([Resp(0, fail=True)] * 4)
    assert weather.fetch_station("Z", tmp_path, session=s, sleep=0) == ("Z", "failed")


def test_cached_station_is_skipped(tmp_path):
    (tmp_path / "C.csv").write_text("day\n1\n")
    s = Session([])
    assert weather.fetch_station("C", tmp_path, session=s) == ("C", "cached")
    assert s.calls == []
