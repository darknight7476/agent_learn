WEATHER_DATA = {
    "北京": {"temperature": 8, "weather": "晴天"},
    "上海": {"temperature": 12, "weather": "多云"},
}


def get_weather(city: str):
    city = city.strip()
    # 查 dict;查不到 → raise ValueError(f"暂不支持该城市: {city}")
    result = WEATHER_DATA.get(city, None)
    if result is None:
        raise ValueError(f"暂不支持该城市: {city}")
    return result
