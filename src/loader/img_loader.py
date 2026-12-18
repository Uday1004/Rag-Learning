# OCR method (simple image extracting)

from rapidocr_onnxruntime import RapidOCR
from pathlib import Path
import base64
# we will give only the base64 string list like (data:image/png;base64,...)
import requests
# we will call a ollama model through the api call like we will set it on our vm machine

from PIL import Image
import pytesseract

# Set explicitly if tesseract is not in your Windows PATH:
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"



orc_engine = RapidOCR()

def load_image_ocr(file_path:str):
    path = Path(file_path)
    result, elaps = orc_engine(str(path))
    # RapidOCR() hamesha 2 cheezein (tuple) ek saath return karta hai:(detected_text_list, timing_info (kitne time me result nikal kar aaya))
    # ocr_engine(str(path)) returns [box, text, confidence], toh item[1] sirf text uthata hai.
    
    lines = [item[1] for item in result] if result else []
    # if result else [] guard isliye ki agar image blank ho toh result None hota hai.

    return [{
        "text":"\n".join(lines),
        "metadata": {
            "source": path.name,
            "file_type": path.suffix.lstrip("."),
            "page": None,
            "method": "ocr",
            "ocr_time": elaps,
        },
    }]


def load_image_tessaract(file_path:str):
    path = Path(file_path)
    text = pytesseract.image_to_string(Image.open(path))
    return [{
        "text":text.strip(),
        "metadata":{
            "source": path.name,
            "file_type": path.suffix.lstrip("."),
            "page": None,
            "method": "tesseract",
        }
    }]


def load_image_vision(file_path:str, model:str = "qwen2.5vl:3b"):
    path = Path(file_path)
    image_b64 = base64.b64encode(path.read_bytes()).decode("utf-8")
    # Image ke raw bytes padho → unhe Base64 me encode karo → aur string me decode karke JSON-ready banao

    prompt = (
        "Extract all readable text from this image as clean Markdown. "
        "Preserve tables as Markdown tables. If there is a chart or diagram, "
        "summarize its key numbers and takeaway concisely."
    )
    # give prompt so that model can understand

    res = requests.post(
        "http://100.66.38.105:11434/api/chat",
        json={
            "model": model,
            "messages": [{
                "role": "user",
                "content": prompt,
                "images": [image_b64],
            }],
            "stream": False,
            # e lagana zaroori hai, warna Ollama chunks stream karta hai aur res.json() crash ho jayega.
            "options": {
            "num_predict": 600,
            "temperature": 0.1,      # kam randomness -> zyada factual extraction
            "repeat_penalty": 1.2,   # 100+ Countries jaisa repeat loop rokta hai
            },
        },
        timeout=300,
        # Local model pehli baar RAM/GPU me load hone + image padhne me 15–60 seconds le sakta hai, isliye 30s kam pad sakta hai.
    )
    if not res.ok:
        print("Ollama error:", res.text)
    res.raise_for_status()
    text = res.json()["message"]["content"]

    return [{
        "text": text,
        "metadata": {
            "source": path.name,
            "file_type": path.suffix.lstrip("."),
            "page": None,
            "method": f"ollama:{model}",
        },
    }]


if __name__ == "__main__":
    images_dir = Path("data/raw/images")

    # ---------------------------------------------------------------------------------

    # for img_path in sorted(images_dir.iterdir()):
    #     if img_path.is_file():
    #         docs = load_image_ocr(img_path)
    #         doc = docs[0]
    #         print(f"=== {doc['metadata']['source']} | time={doc['metadata']['ocr_time']} ===")
    #         print(doc["text"])
    #         print()

    # -----------------------------------------------------------------------------------

    for img_path in sorted(images_dir.iterdir()):
        if img_path.is_file():
            docs = load_image_tessaract(img_path)
            doc = docs[0]
            print(f"=== {doc['metadata']['source']}")
            print(doc["text"])


    # -----------------------------------------------------------------------------------
    # for img_path in sorted(images_dir.iterdir()):
    #     if img_path.is_file():
    #         docs = load_image_vision(img_path, model="qwen2.5vl:3b")
    #         doc = docs[0]
    #         print(f"=== {doc['metadata']['source']} | method={doc['metadata']['method']} ===")
    #         print(doc["text"])
    #         print()

# Screenshot 1 (3 mobile/desktop previews ek saath): OCR ne teeno screens ka text aapas me mix kar diya (Welcome to, Pixel 7 Pro, iPhone 14 Pro, Earth Ecology Trust repeat hokar).
# Screenshot 2 (Dashboard + Docker table):
# Donut charts (56%, 13%, 11%, Memory, VCPU, Storage) alag-alag lines me toot gaye — ye nahi pata chalta kaunsa % kis resource ka hai!
# Table ke columns (TYPE, NAME, STATUS, PORT, CREATE DATE) ek ke neeche ek aa gaye, aur kuch icons/buttons galat read hue (used → pasn, SSH → HSS, Edit → 31P3).

# Yahi reason hai ki UI screenshots, charts, aur tables par Local OCR weak padta hai aur Vision LLM (load_image_vision) jeet jaata hai!

    # -------------------------------------------------------------------------------------
