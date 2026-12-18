# RAG Data Preparation Guide

This guide explains how raw company files become clean, well-labelled chunks that a RAG system can search. It covers three stages: data collection, data processing and chunking. Embeddings and vector databases are covered in a separate guide.

## 1. Data Collection

Data collection means reading files from different sources and turning them into one common format. Every piece of text must keep its metadata, so we always know where it came from.

### 1.1 Supported File Types

| Extension | Library | One document is | Main risk |
| --- | --- | --- | --- |
| .pdf | pymupdf | one page | broken lines, scanned pages |
| .docx | python-docx | the whole file | tables are stored separately |
| .xlsx | openpyxl | one sheet | formulas instead of values |
| .txt | pathlib | the whole file | wrong encoding |
| .md | pathlib | the whole file | very long files |

### 1.2 The Common Document Shape

Every loader returns a list of dictionaries with the same keys:

```python
{
    "text": "the text of this page or sheet",
    "metadata": {
        "source": "report.pdf",
        "file_type": "pdf",
        "page": 3,
    },
}
```

Excel documents add a `sheet` key. Word, text and Markdown documents use `None` for the page, because they have no fixed pages.

### 1.3 Metadata Rules

- Store the file name, not the full path. Paths change when files move between computers.
- Count pages from 1, because users count pages from 1.
- Never change metadata while cleaning text.
- Copy all metadata into every chunk, and add the chunk number and method name.

### 1.4 Handling Bad Files

A folder may contain files that cannot be read: password-protected PDFs, corrupted Word files or unsupported formats like images. The loader should skip these files, print a clear warning and continue with the rest of the folder. One bad file must never stop the whole pipeline.

## 2. Data Processing

Raw text is rarely ready to use. Processing has two parts: cleaning the text and converting it into Markdown.

### 2.1 Common Problems in Extracted Text

1. Words split across lines with a hyphen, such as "informa-" and "tion".
2. Many spaces or tabs between words.
3. Page numbers in the middle of the text, like "Page 4 of 12".
4. The same header or footer repeated on every page.
5. Three or more empty lines in a row.
6. Special characters such as the non-breaking space.

### 2.2 Cleaning Rules

Remove extra spaces, join hyphenated words and drop lines that only contain a page number. Squeeze long runs of empty lines into a single empty line. **Keep the newlines.** Paragraph chunking and Markdown chunking both depend on them.

To find repeated headers and footers, look at the first and last line of every page. If the same line appears on more than half of the pages, it is not real content and can be removed.

### 2.3 Converting to Markdown

| Source element | Markdown |
| --- | --- |
| Heading 1 | `# Title` |
| Heading 2 | `## Title` |
| Heading 3 | `### Title` |
| Bullet item | `- item` |
| Numbered item | `1. item` |
| Table row | `| a | b | c |` |
| Bold text | `**bold**` |

A small helper that builds a heading line:

```python
# a hash sign inside a code block is NOT a heading
def heading(text, level):
    return "#" * level + " " + text
```

### 2.4 Checking the Result

Always open the Markdown output and read it. Check that the headings are in the right order, that lists look like lists and that tables have the same number of cells in every row. Ten minutes of reading here can save days of debugging later.

## 3. Chunking

Chunking cuts each document into smaller pieces. Good chunks are small enough to be precise and big enough to be understood on their own.

### 3.1 The Five Methods

| Method | Cuts at | Strength | Weakness | Best for |
| --- | --- | --- | --- | --- |
| Fixed-size | every N characters | simple and fast | cuts words and sentences | quick tests |
| Sentence | sentence ends | never cuts a sentence | sizes vary a lot | FAQs and short text |
| Paragraph | blank lines | one idea per chunk | huge paragraphs stay huge | articles |
| Recursive | paragraph, line, sentence, word | respects structure and size | slightly more complex | most files |
| Markdown-header | headings | chunks know their section | needs real headings | manuals and policies |

### 3.2 Chunk Size and Overlap

Start with a chunk size between 500 and 1,000 characters and an overlap of about 10 percent. Smaller chunks give more precise search results but less context. Larger chunks give more context but more noise. Overlap protects ideas that sit on the border between two chunks.

### 3.3 Recursive Splitting Step by Step

1. If the text is shorter than the limit, keep it as one chunk.
2. Otherwise split it at blank lines and pack the paragraphs into chunks.
3. If one paragraph is still too long, split it at single newlines.
4. If a line is still too long, split it at sentence ends.
5. As a last resort, split at spaces or even single characters.

### 3.4 Markdown-Header Splitting

Walk through the document line by line. When a heading appears, close the current section and start a new one. Remember the full heading path, for example `RAG Data Preparation Guide > Chunking > Chunk Size and Overlap`, and store it in the metadata of every chunk. If a section is longer than the limit, split it again with the recursive method.

### 3.5 Choosing a Method

Start with recursive chunking. If your documents have clear headings, compare it with Markdown-header chunking. Read at least twenty chunks from each method and ask whether each chunk makes sense on its own. Choose the method that passes this test most often.

## 4. Checklist Before Moving On

- [ ] Every file in the folder was loaded or skipped with a warning.
- [ ] Every document has source, file type and page or sheet.
- [ ] Cleaned text has no page numbers or repeated headers.
- [ ] Markdown headings match the original document.
- [ ] Tables are complete and not mixed into sentences.
- [ ] Chunks are below the size limit and make sense alone.
- [ ] Every chunk still has its metadata.

## 5. Glossary

- **Chunk:** a small piece of a document that is searched and given to the model.
- **Metadata:** information about the text, such as file name and page number.
- **Overlap:** text shared by two neighbouring chunks.
- **OCR:** optical character recognition, turning images of text into real text.
- **Separator:** the character or string used to split text, such as a blank line.
