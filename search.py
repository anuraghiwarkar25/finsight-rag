import pymupdf

doc = pymupdf.open("data/2024_Tesla.pdf")
word = "lawsuit"

for i in range(len(doc)):
    text = doc[i].get_text().lower()
    if word in text:
        print("Mila page", i + 1, "pe")