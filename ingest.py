from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

import pymupdf
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PointStruct,
    VectorParams,
)

from chunking import make_chunks
from rag import client, embed


# Ek PDF ko database mein daalo.
# on_progress har step pe bulaya jata hai, taaki page pe progress dikhe.
def ingest_pdf(pdf_file, on_progress=print):
    year, company = pdf_file.stem.split("_")

    on_progress("Reading PDF", 5)
    with pymupdf.open(pdf_file) as doc:
        pages = [page.get_text() for page in doc]

    on_progress("Splitting into chunks", 10)
    chunks = []
    for page_number, text in enumerate(pages, start=1):
        for chunk in make_chunks(text):
            if chunk.strip():
                chunks.append((page_number, chunk))
    if not chunks:
        raise ValueError("No text found. This PDF may be a scanned image.")

    points = []
    for i, (page_number, chunk) in enumerate(chunks):
        points.append(PointStruct(
            id=str(uuid5(NAMESPACE_URL, f"{pdf_file.stem}-{i}")),
            vector=embed("search_document: " + chunk),
            payload={"company": company, "year": year, "page": page_number, "text": chunk},
        ))
        if i % 10 == 0:
            on_progress("Creating embeddings", 10 + int(85 * i / len(chunks)))

    on_progress("Saving to database", 97)
    if not client.collection_exists("reports"):
        client.create_collection(
            "reports",
            vectors_config=VectorParams(size=768, distance=Distance.COSINE),
        )
    # Isi company ka purana data hatao, taaki do baar na aaye
    client.delete("reports", points_selector=Filter(must=[
        FieldCondition(key="company", match=MatchValue(value=company)),
        FieldCondition(key="year", match=MatchValue(value=year)),
    ]))
    client.upsert("reports", points=points)
    on_progress("Done", 100)
    return len(points)


# "python ingest.py" data folder ki saari PDFs dobara daalta hai
if __name__ == "__main__":
    if client.collection_exists("reports"):
        client.delete_collection("reports")
    for pdf_file in sorted(Path("data").glob("*_*.pdf")):
        count = ingest_pdf(pdf_file, on_progress=lambda step, percent: None)
        print(pdf_file.name, "-", count, "chunks saved")
    client.close()
