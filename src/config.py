# ollama url + emebedding model (converts chunks to num)
import os
from dotenv import load_dotenv

load_dotenv()

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")

#--------------------------------------------------------------------

LLM_MODEL = 'qwen2.5:3b'
EMBED_MODEL = "nomic-embed-text"

# prefixes for indentify - which is question, which is document

DOC_PREFIX = "search_document: "
QUERY_PREFIX = "search_query: "
