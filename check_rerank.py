from fastembed.rerank.cross_encoder import TextCrossEncoder

from rag import search, client

reranker = TextCrossEncoder("Xenova/ms-marco-MiniLM-L-6-v2")

question = "What was Microsoft's net income in 2024?"
number = "88,136"

# Round 1: 8 chunks lao
hits = search(question, ["Microsoft"])

# Round 2: har chunk ko naya score do
texts = [hit.payload["text"] for hit in hits]
scores = list(reranker.rerank(question, texts))

# Bade score wala upar
pairs = list(zip(scores, hits))
pairs.sort(key=lambda pair: pair[0], reverse=True)

for score, hit in pairs:
    found = number in hit.payload["text"]
    print("Page", hit.payload["page"], "score", round(score, 2), "- sahi number hai?", found)

client.close()