import ollama
from pathlib import Path
from qdrant_client import QdrantClient
from qdrant_client.models import FieldCondition, Filter, MatchValue

COMPANIES = sorted({pdf.stem.split("_")[1] for pdf in Path("data").glob("*.pdf")})
client = QdrantClient(path="qdrant_data")


def embed(text):
    result = ollama.embed(model="nomic-embed-text", input=text)
    return result["embeddings"][0]


def find_companies(question):
    found = []
    for company in COMPANIES:
        if company.lower() in question.lower():
            found.append(company)
    return found


# Helper: sahi chunks lao
def search(question, companies):
    search_text = question.replace("revenue", "revenue (total net sales)")
    hits = []
    for company in companies:
        result = client.query_points(
            "reports",
            query=embed("search_query: " + search_text),
            query_filter=Filter(
                must=[FieldCondition(key="company", match=MatchValue(value=company))]
            ),
            limit=8,
        )
        hits.extend(result.points)
    if "pro forma" not in question.lower():
        hits = [hit for hit in hits if "pro forma" not in hit.payload["text"].lower()]
    return hits


# Sab jodo aur AI se jawab lo
def ask(question):
    companies = find_companies(question)
    if not companies:
        return "Which company? " + ", ".join(COMPANIES)

    hits = search(question, companies)
    context = "\n\n".join(
        f"[{hit.payload['company']}, Page {hit.payload['page']}]\n{hit.payload['text']}"
        for hit in hits
    )

    prompt = f"""Answer using only the text below.
If the answer is not there, say "I don't know".
Always write the unit, for example "$500 million".
Use actual reported numbers, not pro forma or "as if" numbers.
End with the page you used, for example (Page 10).

Text: {context}

Question: {question}"""

    response = ollama.chat(
        model="llama3.1:8b",
        messages=[{"role": "user", "content": prompt}],
    )
    return response["message"]["content"]


# Yeh hissa sirf "python rag.py" pe chalega
if __name__ == "__main__":
    question = input("Question: ")
    print("Answer:", ask(question))
    client.close()