import ollama

def embed(text):
    result = ollama.embed(model="nomic-embed-text", input=text)
    return result["embeddings"][0]

def similarity(a, b):
    return sum(x * y for x, y in zip(a, b))

lawsuit = embed("lawsuit")
litigation = embed("litigation")
banana = embed("banana")

print("Kitne numbers:", len(lawsuit))
print("lawsuit vs litigation:", similarity(lawsuit, litigation))
print("lawsuit vs banana:", similarity(lawsuit, banana))