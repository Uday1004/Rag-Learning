from pathlib import Path
import pymupdf
from docx import Document
from openpyxl import load_workbook
from src.loader.img_loader import load_image_ocr,load_image_vision


def load_txt_md_file(file_path: str):
    path = Path(file_path)
    text = path.read_text(encoding="utf-8")
    return [{
        "text": text,
        "metadata": {
            "source": path.name,
            "file_type": path.suffix.lstrip("."),
            "page": None,
            "created_at": path.stat().st_ctime_ns,  # optional extra
        },
    }]

def load_pdf(file_path: str):
    path = Path(file_path)
    docs = []
    with pymupdf.open(path) as pdf:
        for page_num,page in enumerate(pdf, start=1):
            text = page.get_text()
            docs.append({
                "text":text,
                "metadata":{
                    "source":path.name,
                    "file_type":path.suffix.lstrip("."),
                    "page":page_num
                },
            })
    return docs

def load_docx(file_path: str):
    path = Path(file_path)
    doc = Document(path)
    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    # yaha tak humne bas paragraph ko load kiya doc me se

    table_lines = []
    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            table_lines.append(" | ".join(cells))
    # yaha tak humne bas tables ko load kiya he empty spaces ko skip karke or hum table lines me laod karege

    all_merge = paragraphs + table_lines
    text = "\n\n".join(all_merge)
    return[{
        "text":text,
        "metadata":{
        "source": path.name,
        "file_type": path.suffix.lstrip("."),
        "page": None,
        }
    }]
    # yaha tak humne table line and paragraphs ko merge kar liya he 



def load_excel(file_path: str):
    path = Path(file_path)
    workbook = load_workbook(path, data_only=True)
    # data_only=True: formula (=A1*2) ki jagah uski cached/calculated value read karega (agar Excel me saved ho)

    docs = []
    for sheet in workbook.worksheets:
        # 1 sheet = 1 document (PDF ke 1 page = 1 doc ki tarah har sheet ke liye alag dict banega)

        lines = []
        for row in sheet.iter_rows(values_only=True):
            cells = ["" if v is None else str(v) for v in row]
            if any(cells):
                lines.append(" | ".join(cells))
        # values_only=True seedha values deta hai; None ko "" aur numbers ko str banaya, blank rows skip ki, aur " | " se joda
        
        docs.append({
            "text":"\n".join(lines),
            "metadata":{
                "source":path.name,
                "file_type":path.suffix.lstrip("."),
                "page":None,
                "sheet":sheet.title,
                # Excel me page nahi hota isliye page=None, aur pehchan ke liye sheet ka naam metadata me rakha
            },
        })
    
    workbook.close()
    # openpyxl 'with' block support nahi karta, isliye Windows par file lock free karne ke liye manually close karte hain
    return docs


LOADERS = {
    ".txt":load_txt_md_file,
    ".md":load_txt_md_file,
    ".pdf":load_pdf,
    ".docx":load_docx,
    ".xlsx":load_excel,
    ".png":load_image_ocr,
    ".jpg":load_image_ocr,
    ".jpeg":load_image_ocr,
}

def load_file(file_path:str):
    path = Path(file_path)
    loader = LOADERS.get(path.suffix.lower())
    if loader is None:
        print(f"Skipping (unsupported type): {path.name}")
        return []
    return loader(path)

# Gloabl loader fucntion to laod the every file type and file

def load_folder(folder):
    all_docs = []
    for path in sorted(Path(folder).rglob("*")):
        if path.is_file():
            try:
                all_docs.extend(load_file(path))
            except Exception as e:
                print(f"Failed to load {path.name}: {e} ")
    return all_docs

# load all folders/sub-folders in a line extend it unders the all_docs



if __name__ == "__main__":
    # for p in ["data/raw/notes.txt", "data/raw/guide.md"]:
    #     docs = load_txt_md_file(p)
    #     doc = docs[0]
    #     print(doc["metadata"], f"chars={len(doc['text'])}")
    #     print(repr(doc["text"][:100]))
    #     print("---")
    # ------------------------------------------------------------------
    # pymupdf gives itself capabilities to extract the metadata and page count and otehrs so i just put block here to check
    # with pymupdf.open("data/raw/report.pdf") as pdf:
    #     print("Pages:", pdf.page_count)
    #     print("PDF Metadata:", pdf.metada    # ------------------------------------------------------------------ta)
    #------------------------------------------------------------------------------

    # path = "data/raw/report.pdf"

    # pdf_doc = load_pdf(path)
    
    # for doc in pdf_doc:
    #     print(f"Page {doc['metadata']['page']}: {len(doc['text'])} chars")
    # print("\nPage 1 preview    :")
    # print(repr(pdf_doc[0]["text"][:200]))
    #------------------------------------------------------------------------------doc_path = "data/raw/report.docx"
    
    # doc_path = "data/raw/report.docx"
    # docs = load_docx(doc_path)
    # doc = docs[0]
    # print("\nDOCX file (merge paragraphs + tables):")
    # print(f"Total length = {len(doc['text'])} chars")
    # print(repr(doc['text'][:200]))

    # print("\nExtracted table lines:")
    # for line in doc["text"].split("\n"):
    #     if "|" in line:
    #         print(line)

    # -------------------------------------------------------------------------------

    # path = "data/raw/products.xlsx"
    # excel_docs = load_excel(path)

    # for doc in excel_docs:
    #     print(f"Sheet: {doc['metadata']['sheet']} | Metadata: {doc['metadata']}")
    #     print(doc["text"])
    #     print("---")
    
    # ----------------------------------------------------------------------------------

    folder_path = "data/raw/"
    # docs = load_folder(folder_path)
    # for d in docs:
    #     m = d["metadata"]
    #     print(f"{m['source']:<15} {m['file_type']:<5} page={str(m['page']):<4} sheet={m.get('sheet')} chars={len(d['text'])}")

    docs = load_folder(folder_path)
    for d in docs:
        m = d["metadata"]
        print(f"{m['source']:<32} {m['file_type']:<5} page={str(m['page']):<4} sheet={str(m.get('sheet')):<14} method={str(m.get('method')):<10} chars={len(d['text'])}")
 