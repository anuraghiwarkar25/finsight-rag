import pymupdf

doc = pymupdf.open("data/2024_Tesla.pdf")
print("Total pages:", len(doc))

page = doc[9]
text = page.get_text()
print(text)