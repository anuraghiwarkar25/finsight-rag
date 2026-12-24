import ollama
from qdrant_client import QdrantClient
from qdrant_client.models import FieldCondition, Filter, MatchValue

def embed(text):
    result = ollama.embed(model="nomic-embed-text", input=text)
    return result["embeddings"][0]

COMPANIES = ["Apple", "Microsoft", "Tesla"]

def find_companies(question):
    found = []
    for company in COMPANIES:
        if company.lower() in question.lower():
            found.append(company)
    return found

client = QdrantClient(path="qdrant_data")
question = input("Question: ")

companies = find_companies(question)
if not companies:
    print("Which company? Apple, Microsoft or Tesla.")
    client.close()
    exit()

search_text = question.replace("revenue", "revenue (total net sales)")
# 1. Retrieval: sabse milte-julte 3 chunks lao
hits = []
for company in companies:
    result = client.query_points(
        "reports",
        query=embed("search_query: " + search_text),
        query_filter=Filter(
            must=[FieldCondition(key="company", match=MatchValue(value=company))]
        ),
        limit=3,
    )
    hits.extend(result.points)

for hit in hits:
    print(hit.payload["company"], "page", hit.payload["page"], "score", round(hit.score, 3))

context = "\n\n".join(
    f"[{hit.payload['company']}, Page {hit.payload['page']}]\n{hit.payload['text']}" for hit in hits
)

# 2. Augmented: chunks aur sawaal jodo
prompt = f"""Answer using only the text below.
If the answer is not there, say "I don't know".
Always write the unit, for example "$500 million".
Use actual reported numbers, not pro forma or "as if" numbers.
End with the page you used, for example (Page 10).

Text: {context}

Question: {question}"""

# 3. Generation: AI se jawab lo
response = ollama.chat(
    model="llama3.1:8b",
    messages=[{"role": "user", "content": prompt}],
)
answer = response["message"]["content"]
print("Answer:", answer)



client.close()