<div align="center">

# 🔍 RAG Learning

**The retrieval half of a RAG system, built by hand in Python, one step at a time.**

No LangChain. Messy files go in, ranked chunks come out, and you can read every step in between.

![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)
![ChromaDB](https://img.shields.io/badge/ChromaDB-vector_store-FF6F61)
![Ollama](https://img.shields.io/badge/Ollama-nomic--embed--text-000000?logo=ollama&logoColor=white)
![Status](https://img.shields.io/badge/status-learning_in_progress-F5A623)

[Try it](#-try-it-in-2-minutes) •
[How it works](#-how-it-works) •
[Chunking](#-5-ways-to-chunk-compared) •
[Search](#-search-keywords-vs-meaning) •
[Evaluation](#-evaluation) •
[Quiz](#-quiz-yourself) •
[Roadmap](#-roadmap)

</div>

---

> [!NOTE]
> There's no LLM answering questions yet. This repo covers everything **before** that step: loading, cleaning, chunking, embedding, search and evaluation. Answer generation is on the [roadmap](#-roadmap).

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

**2.** Point `src/config.py` at your own Ollama server:

```python
OLLAMA_URL = "http://localhost:11434"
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

## 🧭 How it works

```mermaid
flowchart LR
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
    R -.-> L["💬 LLM answer<br/>(next)"]
```

BM25 and Chroma are two separate searches today. Merging them is the next step.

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

## ✂️ 5 ways to chunk, compared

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

## 🗺️ Roadmap

- [x] Load PDF, DOCX, XLSX, Markdown, text and images
- [x] Clean and convert to Markdown
- [x] Five chunking methods
- [x] Embeddings with Ollama
- [x] NumPy and ChromaDB vector search with metadata filters
- [x] Hit rate and MRR evaluation
- [x] BM25 keyword search
- [ ] Hybrid search (BM25 + embeddings)
- [ ] LLM answers based on the retrieved chunks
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
└── src/
    ├── config.py       # Ollama URL, model and prefixes
    ├── pipeline.py     # Raw files to chunks
    ├── to_markdown.py  # Converters
    ├── cleaner.py      # Text cleanup
    ├── loader/         # File and image loaders
    ├── chunker/        # Five chunking methods
    ├── embedding/      # Ollama client and similarity demo
    ├── store/          # NumPy and Chroma stores
    ├── retrieval/      # Semantic and BM25 search
    └── evaluation/     # Hit rate and MRR
```

</details>

<details>
<summary><b>Where to start reading</b></summary>

<br>

1. [`make_chunks.py`](src/chunker/make_chunks.py): how text and metadata stay together
2. [`recursive_chunks.py`](src/chunker/recursive_chunks.py): the most useful chunker, with a worked example
3. [`numpy_store.py`](src/store/numpy_store.py): what a vector database does inside
4. [`retrieve.py`](src/retrieval/retrieve.py): the pieces working together

The code comments are learning notes in Hinglish, often with JavaScript comparisons.

</details>

<details>
<summary><b>🛠️ Something not working?</b></summary>

<br>

| Problem | Fix |
| --- | --- |
| `No module named 'src'` | Run from the repo root with `python -m src...` |
| Connection error or timeout on port 11434 | Start Ollama and check `OLLAMA_URL` in `src/config.py` |
| 404 from Ollama | Run `ollama pull nomic-embed-text` |
| Tesseract not found | Only the optional Tesseract demo needs it. Set its path in `src/loader/img_loader.py` |
| Vision model can't connect | Its URL is set separately, inside `load_image_vision` in `img_loader.py` |

</details>

---

<div align="center">

Built by [Uday Solanki](https://udaysolanki.vercel.app) while learning RAG from the ground up.

</div>
