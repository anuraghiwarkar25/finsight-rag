# FinSight

FinSight reads a company's annual report (PDF) and turns it into a one-page dashboard. You can also ask questions about the report and get answers with page numbers.

Everything runs on your own computer with free, open-source tools. No API keys and no paid services.

![FinSight dashboard](screenshot.png)

## What it does

- **Upload any annual report.** The app reads the PDF, saves it to a vector database and builds a page for that company.
- **Key numbers.** Revenue, net income, operating income, cash flow, assets and liabilities.
- **Growth drivers and risks.** Written by a local AI model, each with its page number.
- **Chat.** Ask about one company or compare several. If the answer is not in the report, the app is told to say "I don't know".

## How it works

```
Upload:    PDF -> pages -> chunks -> embeddings -> Qdrant
Numbers:   find the right page -> rebuild table rows -> read the correct year -> check
Question:  question -> 8 closest chunks -> Llama 3.1 -> answer with page number
```

| Part | Tool |
|---|---|
| Language model | Llama 3.1 8B, running in Ollama |
| Embeddings | nomic-embed-text, running in Ollama |
| Vector database | Qdrant (local mode) |
| PDF reading | PyMuPDF |
| Server | FastAPI |
| Page | HTML, CSS and JavaScript |

## Results

| Test | Score |
|---|---|
| Questions answered correctly (`evaluate.py`) | 13 of 13 |
| Key numbers read correctly for Apple, Microsoft and Tesla (`extract.py`) | 18 of 18 |

These are small test sets, and I improved the app while looking at most of them. Treat the scores as a check that it works, not as proof for every report.

## Problems I found and fixed

**Table numbers were wrong.** The AI first read the key numbers directly from the PDF text and got only 9 of 18 right. PDF text breaks each table row into separate lines, so the AI could not tell which number belonged to which label. I rebuilt the rows from word positions and let code pick the number. The AI is now only a backup for this step. The score went to 18 of 18.

**The right chunk was not reaching the AI.** Two questions failed because the correct chunk ranked 5th and 8th, and the app only used the top 3. It now uses the top 8.

**A "what if" number was given as the real one.** Microsoft's report includes pro forma figures, which show results as if a purchase had happened earlier. The AI picked one of these as the actual net income. The app now skips pro forma text unless you ask for it.

**Different words for the same thing.** Apple writes "net sales" where others write "revenue". The search now looks for both.

## Checks on the numbers

- A number suggested by the AI is used only if it appears on that page.
- Assets must equal liabilities plus equity, within 1%. The page shows a warning if they do not.
- The page lists where the numbers came from, so you can check them in the PDF.

## Run it

You need Python 3.11 or newer and [Ollama](https://ollama.com).

```
ollama pull llama3.1:8b
ollama pull nomic-embed-text

python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

python ingest.py
python server.py
```

Then open http://127.0.0.1:8000

On Mac or Linux, use `source .venv/bin/activate` to activate the environment.

## Main files

| File | Job |
|---|---|
| `server.py` | Serves the page and the API |
| `web/index.html` | The dashboard |
| `ingest.py` | Reads PDFs into the database |
| `chunking.py` | Splits pages into chunks |
| `rag.py` | Search and question answering |
| `extract.py` | Reads the key numbers, growth drivers and risks |
| `evaluate.py` | Tests the answers |

## Limits

- Scanned PDFs do not work, because they contain images instead of text.
- It works best with US annual reports (Form 10-K). Other formats are less tested.
- It is made for one user on one computer and has no login.
- It is a learning project. Do not use it for investment decisions.
