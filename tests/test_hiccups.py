"""Small mistakes of the writer and a busy Google must never stop a video."""
from engine import gemini


def test_busy_google_is_asked_again(monkeypatch):
    said = iter([(None, "503")] * 3 + [({"ok": 1}, "")])
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    monkeypatch.setattr(gemini.time, "sleep", lambda s: None)
    monkeypatch.setattr(gemini, "_try", lambda *a: next(said))
    assert gemini.ask("hi", light=True) == {"ok": 1}


def test_a_used_up_key_is_not_asked_forever(monkeypatch):
    calls = []
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    monkeypatch.setattr(gemini.time, "sleep", lambda s: None)
    monkeypatch.setattr(gemini, "_try", lambda *a: calls.append(1) or (None, "429"))
    assert gemini.ask("hi", light=True) is None and len(calls) <= 6
