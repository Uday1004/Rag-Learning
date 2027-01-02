<div align="center">

# 🔍 RAG Learning

**A RAG system built one step at a time: from messy files to a chat app that answers with sources.**

Retrieval is written by hand in Python. The agent uses LangGraph, the API uses FastAPI and the chat screen uses React.

![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)
![ChromaDB](https://img.shields.io/badge/ChromaDB-vector_store-FF6F61)
![Ollama](https://img.shields.io/badge/Ollama-nomic--embed--text-000000?logo=ollama&logoColor=white)
![Status](https://img.shields.io/badge/status-learning_in_progress-F5A623)

[Try it](#-try-it-in-2-minutes) •
[Chat app](#-run-the-chat-app) •
[How it works](#-how-it-works) •
[Chunking](#-5-ways-to-chunk-compared) •
[Search](#-search-keywords-vs-meaning) •
[Evaluation](#-evaluation) •
[Quiz](#-quiz-yourself) •
[Roadmap](#-roadmap)

</div>

---

## 🚀 Try it in 2 minutes

Keyword search runs offline on the chunks already in the repo. No Ollama, no API key.

```bash
git clone https://github.com/Uday1004/Rag-Learning.git
cd Rag-Learning
python -m venv venv

# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
python -m src.retrieval.bm25_search
```

You should see this (text shortened):

```text
>>> What is the price of FUR-002?
13.36 products.xlsx '| SKU | Name | Category | Price (Rs.) | Stock | ...'
8.54 report.docx 'Our mission is to give every small business ...'
8.54 report.pdf 'Our mission is to give every small business ...'
```

The right spreadsheet comes first. Run every command from the repo root, using `python -m`.

<details>
<summary><b>🧠 Turn on semantic search (needs Ollama)</b></summary>

<br>

**1.** Install [Ollama](https://ollama.com) and pull the embedding model:

```bash
ollama pull nomic-embed-text
```

**2.** Ollama on another machine? Create a `.env` file in the repo root. Without it, `http://localhost:11434` is used:

```text
OLLAMA_URL=http://your-server:11434
```

**3.** Ask questions. The Chroma database is already in the repo, so there's nothing to index first:

```bash
python -m src.retrieval.retrieve
```

To ask your own question:

```bash
python -c "from src.retrieval.retrieve import retrieve, show; show(retrieve('How many days of notice do I need to give?'))"
```

</details>

<details>
<summary><b>📁 Use your own files</b></summary>

<br>

Put files in `data/raw/` (subfolders are fine), then run:

```bash
# 1. Load, clean, convert to Markdown and chunk
python -m src.pipeline

# 2. Embed the chunks (needs Ollama)
python -m src.embedding.embedder

# 3. Store the vectors in Chroma
python -c "import json; from src.store.chroma_store import index_chunks; d=json.load(open('data/embeddings/emb_recursive.json', encoding='utf-8')); print(index_chunks(d['chunks'], 'chunks_recursive').count(), 'chunks indexed')"
```

Swapping out the sample files? Delete `data/chroma/` before step 3. Indexing adds and updates chunks but never removes old ones.

</details>

## 💬 Run the chat app

You need [Ollama](https://ollama.com), Node.js and a [Gemini API key](https://aistudio.google.com/apikey).

**1.** Pull the models. `nomic-embed-text` is always needed for search. `qwen2.5:3b` is only needed if you pick Qwen on the screen.

```bash
ollama pull nomic-embed-text
ollama pull qwen2.5:3b
```

**2.** Create `.env` in the repo root. `RAG_API_KEY` is any long random text you choose; it protects your own API.

```text
OLLAMA_URL=http://localhost:11434
GEMINI_API=your-gemini-key
RAG_API_KEY=your-own-random-key
```

**3.** Start the API:

```bash
uvicorn src.api.main:app --reload
```

**4.** Start the screen in a second terminal, then open http://localhost:5173:

```bash
cd frontend
npm install
npm run dev
```

On the screen you can switch between Gemini and Qwen, and between streaming and normal answers. Each answer shows how long it took.

> [!IMPORTANT]
> With Gemini, your question and the retrieved chunks are sent to Google. Don't use private documents on the free tier.

### How a question is answered

```mermaid
flowchart LR
    U(["❓ Question"]) --> API["FastAPI<br/>checks the key"]
    API --> L["💬 LLM"]
    L -->|"needs facts"| T["🔎 search_doc<br/>top 5 chunks"]
    T --> L
    L -->|"ready"| A["Answer + source"]
    M[("SQLite<br/>chat memory")] <--> L
```

The LLM decides whether to search, what to search for and how many times. If the documents don't have the answer, it says so.

| Route | What it does |
| --- | --- |
| `GET /health` | Shows that the server is up |
| `POST /ask` | Returns the full answer as JSON |
| `POST /ask/stream` | Sends the answer in pieces as plain text |

Both `POST` routes need the `X-API-Key` header and this body. `model` is optional: `gemini` (default) or `qwen`.

```json
{"question": "When is salary paid?", "thread_id": "chat-1", "model": "gemini"}
```

The same `thread_id` continues the same chat, even after a restart.

📂 [`src/graph/agent_graph.py`](src/graph/agent_graph.py) · [`src/api/main.py`](src/api/main.py) · [`frontend/src/`](frontend/src)

## 🧭 How it works

```mermaid
flowchart TD
    A["📄 Raw files<br/>PDF, DOCX, XLSX<br/>MD, TXT, images"] --> B["📝 Convert<br/>to Markdown"]
    B --> C["🧹 Clean"]
    C --> D["✂️ Chunk"]
    D --> E["🔢 Embed<br/>nomic-embed-text"]
    E --> F[("🗄️ ChromaDB")]
    D --> G["🔤 BM25 index"]
    Q(["❓ Question"]) --> F
    Q --> G
    F --> R["🎯 Top-k chunks"]
    G --> R
    R --> L["💬 LLM answer"]
```

The chat app uses the Chroma search. BM25 is a separate search for now; merging the two is on the roadmap.

**Open a stage to see what it does:**

<details>
<summary><b>1. Convert</b>: every file type becomes Markdown</summary>

<br>

| File | Tool | One document is |
| --- | --- | --- |
| `.pdf` | pymupdf4llm | one page |
| `.docx` | python-docx | the whole file |
| `.xlsx` | openpyxl | one sheet |
| `.md`, `.txt` | pathlib | the whole file |
| `.png`, `.jpg`, `.jpeg` | RapidOCR | one image |

Every document has the same shape, so later stages don't care where it came from:

```python
{"text": "...", "metadata": {"source": "report.pdf", "file_type": "pdf", "page": 6}}
```

`img_loader.py` has two more image readers to compare: Tesseract and a vision model (`qwen2.5vl:3b`). OCR reads plain text well but scrambles charts and tables, because it loses the layout.

📂 [`src/to_markdown.py`](src/to_markdown.py) · [`src/loader/`](src/loader)

</details>

<details>
<summary><b>2. Clean</b>: remove what would pollute search</summary>

<br>

- Joins words split across lines (`techni-` + `que` → `technique`)
- Drops page numbers and extra whitespace
- Removes PDF headers and footers, meaning first or last lines repeated on more than half the pages

📂 [`src/cleaner.py`](src/cleaner.py)

</details>

<details>
<summary><b>3. Chunk</b>: cut documents into searchable pieces</summary>

<br>

There are five methods, [compared below](#-5-ways-to-chunk-compared). Each chunk keeps its source, page or sheet, so a result can always be traced back.

📂 [`src/chunker/`](src/chunker)

</details>

<details>
<summary><b>4. Embed</b>: turn text into 768 numbers</summary>

<br>

Similar meanings get similar vectors. `nomic-embed-text` expects a prefix that says which side the text is on:

```python
DOC_PREFIX   = "search_document: "
QUERY_PREFIX = "search_query: "
```

Chunks are embedded in batches of 32.

📂 [`src/embedding/embedder.py`](src/embedding/embedder.py)

</details>

<details>
<summary><b>5. Store</b>: first by hand, then with Chroma</summary>

<br>

`numpy_store.py` is a tiny vector database. Its core is one line:

```python
scores = matrix @ q
```

`chroma_store.py` does the same job, and adds saving to disk and metadata filters. Given the same vector, both return the same top scores.

📂 [`src/store/`](src/store)

</details>

<details>
<summary><b>6. Retrieve</b>: find the best chunks, or admit there aren't any</summary>

<br>

```python
from src.retrieval.retrieve import retrieve, retrieve_good

# Search one file only
retrieve("When is salary paid?", k=3, where={"source": "report.pdf"})

# Drop weak matches (score below 0.6)
retrieve_good("What is the capital of France?")
```

Vector search always returns *something*, even when the answer isn't in your data. The score cutoff is what makes "I don't know" possible. The 0.6 value is a starting guess, not a tuned number.

📂 [`src/retrieval/retrieve.py`](src/retrieval/retrieve.py)

</details>

## 🔪 5 ways to chunk, compared

All five, run on the same 20 sample documents:

| Method | Chunks | Average size | Biggest chunk | Trade-off |
| --- | ---: | ---: | ---: | --- |
| Fixed size | 134 | 460 | 500 | Keeps the limit, but cuts words in half |
| Sentence | 115 | 576 | **6,845** | Clean cuts, no size limit |
| Paragraph | 74 | 755 | **6,827** | Keeps ideas whole, but one long block breaks the 800 limit |
| **Recursive** (default) | 148 | 377 | 500 | Keeps the limit and picks the cleanest cut that fits |
| Markdown header | 132 | 420 | 809 | Each chunk carries its heading |

<sub>Sizes are in characters. Each method uses its default settings.</sub>

Recursive chunking tries the gentlest cut first and only gets rougher when a piece is still too big:

```mermaid
flowchart LR
    A["Paragraph"] -->|"too big"| B["Line"]
    B -->|"too big"| C["Sentence"]
    C -->|"too big"| D["Word"]
    D -->|"too big"| E["Character"]
```

<details>
<summary><b>🎮 Try another method</b></summary>

<br>

```bash
python -c "import json; from src.chunker.chunkers import chunks_doc; docs=json.load(open('data/processed/documents.json', encoding='utf-8')); c=chunks_doc(docs, 'markdown_header'); print(len(c), 'chunks'); print(c[0]['text'])"
```

Replace `markdown_header` with `fixed_size`, `sentence`, `paragraph` or `recursive`.

</details>

## 🔎 Search: keywords vs. meaning

| | BM25 | Embeddings |
| --- | --- | --- |
| Matches | Exact words | Meaning |
| Good at | Codes and names, like `FUR-002` | Rephrased questions |
| Weak at | Questions that share no words with the answer | Rare IDs and codes |
| Needs Ollama | No | Yes |

One question from the test set shows the gap:

> **"how many days before I can quit?"**
>
> The handbook calls this a *notice period*. BM25 looks for matching words, so it misses the right page.

That's the case for hybrid search.

## 📊 Evaluation

[`data/eval/questions.json`](data/eval/questions.json) holds 13 questions, each with the place its answer lives.

- **Hit rate:** how often the right chunk is in the top 5
- **MRR:** how high it ranks (1st = 1.0, 2nd = 0.5, 3rd = 0.33, missing = 0)

| Search | Hit rate @5 | MRR |
| --- | ---: | ---: |
| BM25 | 0.923 (12 of 13) | 0.923 |
| Embeddings | Run it below | Run it below |

```bash
# Scores embedding search (needs Ollama)
python -m src.evaluation.retrieval_evaluation
```

> [!WARNING]
> Don't read too much into that BM25 score. Thirteen questions is a small test, and most of them reuse the documents' own words, which favours keyword search.

### Are the answers right?

The scores above only check the search. This script asks the agent 15 questions and checks each answer for the key fact:

```bash
python -m src.evaluation.answer_evaluation
```

Latest run with Gemini: **14 of 15**. The score can change between runs, because the LLM doesn't write the same answer every time.

The set includes Hinglish, a price calculation, a false claim ("We get 5 work from home days a week, right?") and questions the documents can't answer.

**Known limits:**

- **Maths:** the one miss was a total. The LLM found both prices but added them up wrong (93,298 instead of 59,298). In earlier runs it got the same question right.
- **Whole-list questions:** "Which is the most expensive product?" passed this time but failed in an earlier run. Search returns 5 chunks, so the LLM may not see every row.

Both need a tool that does the work in code, for example SQL on the product table.

## 🧩 Quiz yourself

Guess first, then click.

<details>
<summary><b>Why not embed a whole document as one vector?</b></summary>

<br>

One vector has to stand for everything in the document, so leave, salary and travel rules blur together. Smaller chunks give each idea its own vector.

</details>

<details>
<summary><b>Why does the paragraph method produce a 6,827-character chunk with an 800 limit?</b></summary>

<br>

It only cuts at blank lines. A block with no blank line inside, such as a big table, stays in one piece. Recursive chunking fixes this by moving on to a smaller separator.

</details>

<details>
<summary><b>Two searches have the same hit rate, but one has a lower MRR. What does that mean?</b></summary>

<br>

Both find the right chunk equally often, but the one with the lower MRR ranks it further down.

</details>

<details>
<summary><b>Can you embed chunks with one model and questions with another?</b></summary>

<br>

No. Each model has its own vector space, so the scores between them would mean nothing.

</details>

## 📍 Roadmap

- [x] Load PDF, DOCX, XLSX, Markdown, text and images
- [x] Clean and convert to Markdown
- [x] Five chunking methods
- [x] Embeddings with Ollama
- [x] NumPy and ChromaDB vector search with metadata filters
- [x] Hit rate and MRR evaluation
- [x] BM25 keyword search
- [x] LLM answers with sources
- [x] LangGraph agent with chat memory
- [x] FastAPI with streaming, and a React chat screen
- [x] Answer evaluation
- [ ] Hybrid search (BM25 + embeddings)
- [ ] SQL tool for questions about whole tables
- [ ] Guardrails
- [ ] RAGAS evaluation

## 📂 Project structure

<details>
<summary><b>Show the folder tree</b></summary>

<br>

```text
Rag-Learning/
├── data/
│   ├── raw/            # Source files
│   ├── processed/      # Cleaned Markdown and documents.json
│   ├── chunks/         # Chunks with metadata
│   ├── embeddings/     # Chunks with vectors
│   ├── chroma/         # Chroma database
│   └── eval/           # Test questions
├── frontend/           # React chat screen
└── src/
    ├── config.py       # Ollama URL, models and prefixes
    ├── pipeline.py     # Raw files to chunks
    ├── to_markdown.py  # Converters
    ├── cleaner.py      # Text cleanup
    ├── loader/         # File and image loaders
    ├── chunker/        # Five chunking methods
    ├── embedding/      # Ollama client and similarity demo
    ├── store/          # NumPy and Chroma stores
    ├── retrieval/      # Semantic and BM25 search
    ├── generate/       # Simplest RAG, without a graph
    ├── graph/          # LangGraph versions; agent_graph.py is the one in use
    ├── api/            # FastAPI routes
    └── evaluation/     # Search scores and answer checks
```

</details>

<details>
<summary><b>Where to start reading</b></summary>

<br>

1. [`make_chunks.py`](src/chunker/make_chunks.py): how text and metadata stay together
2. [`recursive_chunks.py`](src/chunker/recursive_chunks.py): the most useful chunker, with a worked example
3. [`numpy_store.py`](src/store/numpy_store.py): what a vector database does inside
4. [`retrieve.py`](src/retrieval/retrieve.py): the pieces working together
5. [`agent_graph.py`](src/graph/agent_graph.py): the LLM using search as a tool

The code comments are learning notes in Hinglish, often with JavaScript comparisons.

</details>

<details>
<summary><b>🛠️ Something not working?</b></summary>

<br>

| Problem | Fix |
| --- | --- |
| `No module named 'src'` | Run from the repo root with `python -m src...` |
| Connection error or timeout on port 11434 | Start Ollama and check `OLLAMA_URL` in `.env` |
| `RAG_API_KEY is missing in .env` | Add it to `.env`, then restart the server |
| 401 from the API | Send the same key as `RAG_API_KEY` in the `X-API-Key` header |
| 404 from Ollama | Run `ollama pull nomic-embed-text` |
| Tesseract not found | Only the optional Tesseract demo needs it. Set its path in `src/loader/img_loader.py` |
| Vision model can't connect | Its URL is set separately, inside `load_image_vision` in `img_loader.py` |

</details>

---

<div align="center">

Built by [Uday Solanki](https://udaysolanki.vercel.app) while learning RAG from the ground up.

</div>
