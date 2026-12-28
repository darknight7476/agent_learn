import os

import pymupdf

path = r"../data/test.pdf"
print("文件是否存在:", os.path.exists(path))
doc = pymupdf.open(path)
print("页数:", doc.page_count)
print("---第1页原文---")
print(doc[0].get_text()[:2000])