from app.ingestion.cleaner import clean_text


def test_clean():
    test_chinese_english = "你好\r\n世界\n这是第二行\n\n\n\n第三段\t结束  多   空格"
    assert clean_text(test_chinese_english) == "你好世界这是第二行\n\n第三段 结束 多 空格"
    text_chinese = "机器学习...。\n深度学习通过...特征，在图像识别中表现优异。"
    assert clean_text(text_chinese) == "机器学习...。深度学习通过...特征，在图像识别中表现优异。"
    text_english = "The quick brown fox jumped over the lazy dog.\nSecond paragraph here."
    assert clean_text(text_english) == "The quick brown fox jumped over the lazy dog. Second paragraph here."
