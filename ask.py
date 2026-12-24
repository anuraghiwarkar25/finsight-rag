import ollama
import pymupdf

doc = pymupdf.open("data/2024_Tesla.pdf")   # PDF kholo
page = doc[9]                               # page 10 lo
context = page.get_text()                   # us page ka text nikalo
question = "What was Tesla's net income in 2024?"

prompt = f"""Answer using only the text below.
If the answer is not there, say "I don't know".
Always write the unit, for example "$500 million".

Text: {context}

Question: {question}"""

response = ollama.chat(
    model="llama3.1:8b",
    messages=[{"role": "user", "content": prompt}],
)

print(response["message"]["content"])