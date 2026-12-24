import ollama
import pymupdf
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from chunking import make_chunks

def embed(text):
    result = ollama.embed(model="nomic-embed-text", input=text)
    return result["embeddings"][0]

# 1. Database kholo
client = QdrantClient(path="qdrant_data")

# 2. Purana data hatao, naya collection banao
if client.collection_exists("reports"):
    client.delete_collection("reports")

client.create_collection(
    "reports",
    vectors_config=VectorParams(size=768, distance=Distance.COSINE),
)

# 3. Har chunk ka embedding banao
doc = pymupdf.open("data/2024_Tesla.pdf")
points = []
for i in range(len(doc)):
    for chunk in make_chunks(doc[i].get_text()):
        if not chunk.strip():
            continue
        points.append(PointStruct(
            id=len(points),
            vector=embed("search_document: " + chunk),
            payload={"page": i + 1, "text": chunk},
        ))

# 4. Sab save karo
client.upsert("reports", points=points)
print("Save hue chunks:", client.count("reports").count)
client.close()