import asyncio


async def test_set_get(cache):
    await cache.set("t:msg", "你好")
    assert await cache.get("t:msg") == "你好"


async def test_get_missing(cache):
    assert await cache.get("t:none") is None


async def test_expire(cache):
    await cache.set("t:2", "hello", expire=2)
    await asyncio.sleep(3)
    assert await cache.get("t:2") is None


async def test_delete(cache):  # 原[4]
    await cache.delete("t:msg")
    assert await cache.get("t:msg") is None
