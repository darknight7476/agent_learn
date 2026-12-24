from app.utils.retry import can_retry, can_replan


def test_retry():
    tries = 1
    assert can_retry(tries)
    tries = 2
    assert can_retry(tries)
    tries = 3
    assert not can_retry(tries)


def test_replan():
    # rounds = 已完成的研究轮次（初始轮 = 1）；最多 3 轮：1、2 轮后可 replan，第 3 轮后不可
    assert can_replan(1)
    assert can_replan(2)
    assert not can_replan(3)
    assert not can_replan(4)
