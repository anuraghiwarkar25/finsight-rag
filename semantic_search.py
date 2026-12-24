from chunking import make_chunks
import ollama
import pymupdf


def embed(text):
    result = ollama.embed(model="nomic-embed-text", input=text)
    return result["embeddings"][0]

def similarity(a, b):
    return sum(x * y for x, y in zip(a, b))

doc = pymupdf.open("data/2024_Tesla.pdf")
question = "Why did Tesla's R&D expenses increase in 2024?"
question_vector = embed("search_query: " + question)

results = []
for i in range(len(doc)):
    for chunk in make_chunks(doc[i].get_text()):
        if not chunk.strip():        # khaali chunk chhod do
            continue
        chunk_vector = embed("search_document: " + chunk)
        score = similarity(question_vector, chunk_vector)
        results.append((score, i + 1, chunk))

results.sort(reverse=True)
top = results[:3]

for score, page_number, chunk in top:
    print("Page", page_number, "score", round(score, 3))

best_page = top[0][1]
context = "\n\n".join(chunk for score, page_number, chunk in top)