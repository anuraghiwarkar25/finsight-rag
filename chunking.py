import pymupdf

def make_chunks(text, size=800):
    chunks = []
    current = ""                               # khaali bag
    for line in text.splitlines():             # ek-ek line lo
        if len(current) + len(line) > size:    # bag bhar jayega?
            chunks.append(current)             # yeh bag rakh do
            current = ""                       # naya bag lo
        current = current + line + "\n"        # line bag mein daalo
    chunks.append(current)                     # last bag
    return chunks

