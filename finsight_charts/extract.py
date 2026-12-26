import json
import re
from pathlib import Path

import ollama
import pymupdf

from rag import client, search

DATA_FILE = Path("companies.json")

# Har statement ko pehchanne ke words
STATEMENTS = {
    "income": ["statements? of (operations|income|earnings)|income statements?|profit and loss", "revenue|net sales", "operating income|income from operations|operating profit|profit before", "net income|net earnings|profit for the", "per share"],
    "balance": ["balance sheets?|financial position", "total assets", "total liabilities|total equity", "current assets", "current liabilities"],
    "cash": ["statements? of cash flows?|cash flows? statements?", "operating activities|from operations", "investing", "financing", "depreciation"],
}
UNITS = {"thousand": 0.001, "million": 1, "billion": 1000, "lakh": 0.01, "crore": 1}


# ---------- Chhote helpers ----------
def ask_json(prompt, fields):
    """AI se jawab lo, lekin sirf in fields wale JSON mein."""
    response = ollama.chat(
        model="llama3.1:8b",
        messages=[{"role": "user", "content": prompt}],
        format={"type": "object", "properties": fields, "required": list(fields)},
        options={"temperature": 0, "num_ctx": 8192},
    )
    return json.loads(response["message"]["content"])


def numbers_in(text):
    return {float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}


def find_page(pages, words):
    """Woh page do jisme sabse zyada words milein. Title upar ho toh extra number."""
    def score(text):
        found = sum(bool(re.search(word, text, re.I)) for word in words)
        title = 2 if re.search(words[0], text[:250], re.I) else 0
        return found + title if len(numbers_in(text)) > 25 else 0

    return max(range(len(pages)), key=lambda i: score(pages[i]))


# ---------- Numbers nikaalna ----------
def read_numbers(text, year, questions):
    """AI number padhta hai, phir hum check karte hain ki woh page pe sach mein hai."""
    fields = {name: {"type": ["number", "null"]} for name in questions}
    wanted = "\n".join(f"- {name}: {meaning}" for name, meaning in questions.items())
    answer = ask_json(
        f"""Read this financial statement and copy the numbers exactly.
Use null if a number is not there. Write a loss as a negative number.
The latest fiscal year is {year}. Its column has the year {year} in the header.

{wanted}

Statement:
{text}""",
        fields,
    )
    real = numbers_in(text)
    return {
        name: answer.get(name)
        if answer.get(name) is not None and abs(answer[name]) in real
        else None
        for name in questions
    }


def extract_company(pdf_file, on_progress=lambda step, percent: None):
    year, company = pdf_file.stem.split("_")
    year = int(year)
    with pymupdf.open(pdf_file) as doc:
        pages = [page.get_text() for page in doc]
    where = {name: find_page(pages, words) for name, words in STATEMENTS.items()}
    income, balance, cash = (pages[where[name]] for name in STATEMENTS)

    on_progress("Finding revenue and profit", 72)
    top = read_numbers(income, year, {
        "revenue": f"total revenue (or total net sales) in {year}",
        "revenue_1": f"total revenue (or total net sales) in {year - 1}",
        "revenue_2": f"total revenue (or total net sales) in {year - 2}",
        "net_income": f"net income in {year}",
        "operating_income": f"operating income (income from operations) in {year}",
    })
    if not top["revenue"]:
        raise ValueError("Total revenue was not found in this report.")

    on_progress("Finding assets and cash flow", 80)
    sheet = read_numbers(balance, year, {
        "total_assets": f"total assets in {year}",
        "total_liabilities": f"total liabilities in {year}",
    })
    flow = read_numbers(cash, year, {
        "cash_flow": f"net cash from operating activities in {year}",
    })

    # Unit aur currency page se pata karo, phir sab million (ya crore) mein badlo
    unit_match = re.search(r"\b(thousand|million|billion|lakh|crore)s?\b", income, re.I)
    unit = unit_match.group(1).lower() if unit_match else "million"
    rupees = unit in ("lakh", "crore") or re.search("₹|INR|rupee", income)
    currency = "₹" if rupees else "€" if "€" in income else "£" if "£" in income else "$"
    fix = lambda value: None if value is None else round(value * UNITS[unit], 2)

    history = {str(year - 2): top["revenue_2"], str(year - 1): top["revenue_1"], str(year): top["revenue"]}
    on_progress("Finding where sales came from", 86)
    parts = find_parts(pages, year, top["revenue"], where["income"])
    on_progress("Finding growth drivers and risks", 92)
    growth, risks = find_points(company, year)

    return {
        "period": f"Annual report {year}",
        "checked": False,
        "pages": sorted(page + 1 for page in set(where.values())),
        "currency": currency,
        "unit": "crore" if unit in ("lakh", "crore") else "million",
        "kpis": {
            "Revenue": fix(top["revenue"]),
            "Net income": fix(top["net_income"]),
            "Operating income": fix(top["operating_income"]),
            "Operating cash flow": fix(flow["cash_flow"]),
            "Total assets": fix(sheet["total_assets"]),
            "Total liabilities": fix(sheet["total_liabilities"]),
        },
        "revenue_history": {y: fix(v) for y, v in history.items() if v},
        "sales_by_part": {name: fix(value) for name, value in parts.items()},
        "growth": growth,
        "risks": risks,
    }


def find_parts(pages, year, revenue, income_page):
    """Revenue ke hisse. Total revenue se match na kare toh mat dikhao."""
    options = [
        i for i, text in enumerate(pages)
        if i != income_page and revenue in numbers_in(text)
        and re.search("segment|categor|product", text, re.I)
    ]
    for i in options[:3]:
        answer = ask_json(
            f"""This page of an annual report splits the total revenue of {year}, which is {revenue:,}.
List the parts of one table that add up to that total. Use only the {year} column.
Do not list the total itself. Copy names and numbers exactly.

Page:
{pages[i]}""",
            {"parts": {"type": "array", "items": {
                "type": "object",
                "properties": {"name": {"type": "string"}, "value": {"type": "number"}},
                "required": ["name", "value"],
            }}},
        )
        real = numbers_in(pages[i])
        parts = {p["name"]: p["value"] for p in answer["parts"] if p["value"] in real and 0 < p["value"] < revenue}
        if 2 <= len(parts) <= 8 and abs(sum(parts.values()) - revenue) <= revenue * 0.01:
            return dict(sorted(parts.items(), key=lambda part: -part[1]))
    return {}


def find_points(company, year):
    """Growth drivers aur risks, page number ke saath."""
    point = {"type": "array", "items": {
        "type": "object",
        "properties": {"text": {"type": "string"}, "page": {"type": "integer"}},
        "required": ["text", "page"],
    }}
    results = []
    for topic, question in {
        "growth drivers, meaning what increased revenue or profit": f"{company} revenue increased driven by growth",
        "risks, meaning what decreased or could hurt the business": f"{company} risks, decreased, uncertainty, adverse effect",
    }.items():
        hits = search(question, [company])
        text = "\n\n".join(f"[Page {hit.payload['page']}]\n{hit.payload['text']}" for hit in hits)
        answer = ask_json(
            f"""From the text below, list up to 3 {topic}, for {company} in {year}.
Each one is a short sentence of at most 12 words, with the page it came from.
Use only facts written in the text.

{text}""",
            {"points": point},
        )
        by_page = {}
        for hit in hits:
            by_page.setdefault(hit.payload["page"], set()).update(numbers_in(hit.payload["text"]))
        results.append([
            [p["text"], p["page"]] for p in answer["points"]
            if p["page"] in by_page and numbers_in(p["text"]) <= by_page[p["page"]]
        ][:3])
    return results


# ---------- Save karna ----------
def load_all():
    return json.loads(DATA_FILE.read_text(encoding="utf-8")) if DATA_FILE.exists() else {}


def save_company(company, details):
    everything = load_all()
    everything[company] = details
    DATA_FILE.write_text(json.dumps(everything, indent=2, ensure_ascii=False), encoding="utf-8")


# "python extract.py": jin companies ke sahi numbers pata hain unpe AI ka exam lo,
# aur jinke numbers nahi hain unke nikaal ke save karo
if __name__ == "__main__":
    right = total = 0
    for pdf_file in sorted(Path("data").glob("*_*.pdf")):
        company = pdf_file.stem.split("_")[1]
        known = load_all().get(company)
        print(f"\n{company}")
        try:
            found = extract_company(pdf_file)
        except Exception as error:
            print("  Failed:", error)
            continue
        if known and known.get("checked"):
            for name, correct in known["kpis"].items():
                total += 1
                right += found["kpis"][name] == correct
                print("  PASS" if found["kpis"][name] == correct else "  FAIL", name, "- AI:", found["kpis"][name], "- correct:", correct)
        else:
            save_company(company, found)
            print("  Saved:", found["kpis"])
    print(f"\nScore: {right}/{total}")
    client.close()
