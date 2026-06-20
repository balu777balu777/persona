"""
rag_pipeline.py — Fixed for latest google-genai SDK.
Uses google.generativeai (genai v1) for embeddings instead of google.genai client.
"""

import os
from pathlib import Path
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
import google.generativeai as genai_embed
import chromadb

from src.config import (
    GEMINI_API_KEY,
    CHROMA_DB_DIR,
    COLLECTION_NAME,
    CHUNK_SIZE,
    CHUNK_OVERLAP,
    TOP_K,
    DATA_DIR,
)

# Configure embedding client once
genai_embed.configure(api_key=GEMINI_API_KEY)


class LocalRAGPipeline:

    def __init__(self, db_dir: str = CHROMA_DB_DIR):
        self.chroma_client = chromadb.PersistentClient(path=db_dir)
        self.collection = self.chroma_client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    def get_embedding(self, text: str) -> list:
        """Returns embedding using google-generativeai SDK (stable API)."""
        result = genai_embed.embed_content(
            model="models/text-embedding-004",
            content=text,
            task_type="retrieval_document",
        )
        return result["embedding"]

    @staticmethod
    def _read_text_file(path: str) -> str:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()

    @staticmethod
    def _read_pdf_file(path: str) -> str:
        reader = PdfReader(path)
        text = ""
        for page in reader.pages:
            extracted = page.extract_text()
            if extracted:
                text += extracted + "\n"
        return text

    def _parse_document(self, path: str) -> str:
        suffix = Path(path).suffix.lower()
        if suffix == ".pdf":
            return self._read_pdf_file(path)
        return self._read_text_file(path)

    def ingest_document(self, doc_path: str) -> int:
        doc_name = Path(doc_path).name
        content = self._parse_document(doc_path)

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
        )
        chunks = splitter.split_text(content)

        existing_ids = set(self.collection.get()["ids"])

        added = 0
        for idx, chunk in enumerate(chunks):
            chunk_id = f"{doc_name}_chunk_{idx}"
            if chunk_id in existing_ids:
                continue
            embedding = self.get_embedding(chunk)
            self.collection.add(
                ids=[chunk_id],
                embeddings=[embedding],
                metadatas=[{"source": doc_name, "chunk_index": idx}],
                documents=[chunk],
            )
            added += 1

        return added

    def ingest_all_documents(self, data_dir: str = DATA_DIR) -> dict:
        supported = {".txt", ".md", ".pdf"}
        summary = {}
        for file in Path(data_dir).iterdir():
            if file.suffix.lower() in supported:
                count = self.ingest_document(str(file))
                summary[file.name] = count
        return summary

    def retrieve_context(self, query: str, top_k: int = TOP_K) -> list:
        if self.collection.count() == 0:
            return []

        # Use retrieval_query task type for querying
        result = genai_embed.embed_content(
            model="models/text-embedding-004",
            content=query,
            task_type="retrieval_query",
        )
        query_vector = result["embedding"]

        results = self.collection.query(
            query_embeddings=[query_vector],
            n_results=min(top_k, self.collection.count()),
            include=["documents", "metadatas", "distances"],
        )

        retrieved = []
        if results and results["documents"]:
            for i in range(len(results["documents"][0])):
                distance = results["distances"][0][i] if results["distances"] else 0.0
                score = max(0.0, 1.0 - distance)
                retrieved.append({
                    "text": results["documents"][0][i],
                    "source": results["metadatas"][0][i]["source"],
                    "chunk_index": results["metadatas"][0][i]["chunk_index"],
                    "score": round(score, 4),
                })
        return retrieved

    def collection_size(self) -> int:
        return self.collection.count()
