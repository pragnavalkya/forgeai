from cadtool_freecad.freecad.event_listener import EventListener

def test_starts_stale():
    listener = EventListener()
    assert listener.is_stale() is True

def test_mark_fresh():
    listener = EventListener()
    listener.mark_fresh()
    assert listener.is_stale() is False

def test_mark_stale():
    listener = EventListener()
    listener.mark_fresh()
    listener.mark_stale()
    assert listener.is_stale() is True

def test_on_change_callback_called():
    listener = EventListener()
    calls = []
    listener.on_change(lambda: calls.append(1))
    listener.mark_stale()
    assert len(calls) == 1

def test_multiple_callbacks():
    listener = EventListener()
    results = []
    listener.on_change(lambda: results.append("a"))
    listener.on_change(lambda: results.append("b"))
    listener.mark_stale()
    assert results == ["a", "b"]
