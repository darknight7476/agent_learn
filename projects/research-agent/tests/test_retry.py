from app.utils.retry import can_retry, can_replan


def test_retry():
    tries = 1
    assert can_retry(tries)
    tries = 2
    assert can_retry(tries)
    tries = 3
    assert not can_retry(tries)


def test_replan():
    assert can_replan(1)
    assert can_replan(2)
    assert can_replan(3)
    assert not can_replan(4)
