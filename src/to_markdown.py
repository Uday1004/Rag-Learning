import json
from docx.enum import style
from docx import Document
from pathlib import Path
import pymupdf4llm
from openpyxl import load_workbook

from src.loader.loaders import load_txt_md_file
from src.loader.img_loader import load_image_ocr, load_image_vision, load_image_tessaract
from src.cleaner import clean_docs

def pdf_to_md(file_path: str):
    path = Path(file_path)
    pages = pymupdf4llm.to_markdown(str(path), page_chunks=True)
    docs = []

    for page_num, page in enumerate(pages, start=1):
        docs.append({
            "text": page["text"],
            "metadata": {
                "source": path.name,
                "file_type": "pdf",
                "page": page_num,
            },
        })
    return docs

def table_to_md(rows):
    if not rows:
        return ""
    header, *body = rows

    lines = [
         "| " + " | ".join(header) + " |",
         "| " + " | ".join("---" for _ in header) + " |",

    ]

    for row in body:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)
# This is the helper function only 


def docx_to_md(file_path:str):
    path = Path(file_path)
    doc = Document(path)

    lines = []

    for p in doc.paragraphs:
        text = p.text.strip()
        if not text:
            continue
        style = p.style.name
         # "Heading 1", "Normal", "List Paragraph"

        if style.startswith("Heading"):
            level = style.replace("Heading", "").strip()
            level = int(level) if level.isdigit() else 1
            # agar level digita he toh usko int me covert karo other wise 1 rahne do
            lines.append("#" * level + " " + text)
            #intro
        elif style == "Title":
            lines.append("# " + text)
        elif "List" in style:
            lines.append("- " + text)
        else:
            lines.append(text)
        lines.append("")         
        # har block ke baad ek blank line

    for table in doc.tables:
        row = [
             [c.text.strip().replace("\n", " ") for c in row.cells]
             for row in table.rows
        ]
        lines.append(table_to_md(row))
        lines.append("")

    return [{
        "text": "\n".join(lines),
        "metadata": {"source": path.name, "file_type": "docx", "page": None},
    }]

    # -----------------------------------------------------------------------------------

def excel_to_md(file_path:str):
    path = Path(file_path)
    wb = load_workbook(path, data_only=True)
    docs = []

    for sheet in wb.worksheets:
        #  Step 1: Har cell ko string banao (None -> "")
        rows = [
            ["" if v is None else str(v).strip() for v in row]
            for row in sheet.iter_rows(values_only=True)
        ]

        # Step 2: Poori tarah empty rows hata do
        rows = [row for row in rows if any(row)] 

        md = f"## {sheet.title}\n\n" + table_to_md(rows)
        docs.append({
            "text": md,
        "metadata": {
            "source": path.name,
            "file_type": "xlsx",
            "page": None,
            "sheet": sheet.title,
        },
        })
    wb.close()
    return docs
        
CONVERTERS = {
    ".pdf": pdf_to_md,
    ".docx": docx_to_md,
    ".xlsx": excel_to_md,
    ".md": load_txt_md_file,
    ".txt": load_txt_md_file,
    ".png": load_image_ocr,
    ".jpg": load_image_ocr,
    ".jpeg": load_image_ocr,
}

def folder_to_md(raw_folder,out_folder):
    out_folder = Path(out_folder)
    md_folder = out_folder / "md"
    md_folder.mkdir(parents=True,exist_ok=True)
    all_docs = []

    for path in sorted(Path(raw_folder).rglob("*")):
        if not path.is_file():
            continue

        converter = CONVERTERS.get(path.suffix.lower())
        if converter is None:
            continue

        docs = clean_docs(converter(path))
        all_docs.extend(docs)

        # Readable .md file save karo (report_docx.md, report_pdf.md — taaki overwrite na ho!)
        full_md = "\n\n".join(d["text"] for d in docs)
        md_name = f"{path.stem}_{path.suffix[1:]}.md"
        (md_folder / md_name).write_text(full_md, encoding="utf-8")

    # Saare docs WITH metadata JSON me save karo (Day 12–14 ke liye)
    with open(out_folder / "documents.json","w",encoding="utf-8") as f:
         json.dump(all_docs, f, ensure_ascii=False, indent=2)
    return all_docs

# md_folder.mkdir(parents=True, exist_ok=True): mkdir -p jaisa — data/processed/md dono folders bana dega, aur pehle se bane hon toh error nahi dega.
  
# clean_docs(converter(path)): Yahan Day 11 (Markdown conversion) aur Day 10 (Cleaning) ek saath jud gaye! Ab report_pdf.md me "Sunrise Software..." header aur "Page 1" bhi clean ho jayega!
  
# f"{path.stem}_{path.suffix[1:]}.md" kyun? Kyunki aapke paas report.docx aur report.pdf dono hain — sirf path.stem rakhoge toh ek doosre ko overwrite kar dega! Isse report_docx.md aur report_pdf.md alag-alag banenge.
  
# json.dump(..., ensure_ascii=False, indent=2): JS ke JSON.stringify(allDocs, null, 2) jaisa; ensure_ascii=False Hindi/non-English characters ko readable rakhta hai.
    







if __name__=="__main__":

    # file_path = "data/raw/report.pdf"
    # pages = pdf_to_md(file_path)
    # print(f"Total pages: {len(pages)}\n")
    # for page in pages:
    #     print("\n" + page["text"] + "\n")
    # print(pages[1]["text"]) 
    # --------------------------------------------------------------------

    # docs = docx_to_md("data/raw/report.docx")
    # print(docs[0]["text"][:1000])
    # print("\n--- TABLES AT END ---\n")
    # print(docs[0]["text"][-1000:])

    #--------------------------------------------------------------------

    # file_path = "data/raw/products.xlsx"
    # docs = excel_to_md(file_path)
    # for d in docs:
    #     print(d["text"][:400])
    #     print("---")
    
    #--------------------------------------------------------------------

    out_folder_path = "data/processed"
    raw_folder_path = "data/raw"

    result = folder_to_md(raw_folder_path, out_folder_path)
    print(f"Saved {len(result)} cleaned Markdown docs to data/processed/")



