import os
from dotenv import load_dotenv
load_dotenv()
from langchain_ollama import OllamaEmbeddings
from langchain_postgres import PGVector
from langchain_core.documents import Document

VECTORSTORE_DB_URL = os.getenv('VECTORSTORE_DB_URL')
VECTORSTORE_COLLECTION = os.getenv('VECTORSTORE_COLLECTION', 'my_docs')
EMBED_MODEL = os.getenv('OLLAMA_EMBED_MODEL', 'nomic-embed-text:latest')

def build_vectorstore_from_texts(texts, metadatas=None, collection_name=None):
    """Create embeddings for provided texts and store into PGVector collection."""
    if collection_name is None:
        collection_name = VECTORSTORE_COLLECTION
    embeddings = OllamaEmbeddings(model=EMBED_MODEL)
    docs = []
    for i, t in enumerate(texts):
        meta = (metadatas[i] if metadatas and i < len(metadatas) else {}) or {}
        docs.append(Document(page_content=t, metadata=meta))
    vectorstore = PGVector.from_documents(docs, embeddings, collection_name=collection_name, connection=VECTORSTORE_DB_URL, use_jsonb=True)
    return vectorstore
