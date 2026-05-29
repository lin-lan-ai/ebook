#!/usr/bin/env python3
"""
ChromaDB RAG 查询接口
用法: python3 rag_query_chroma.py "你的问题" [top_k]
"""
import sys, json
from chromadb.config import Settings
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings
import numpy as np
import chromadb

class LightEmbedding(EmbeddingFunction):
    def __call__(self, input: Documents) -> Embeddings:
        result = []
        for text in input:
            vec = np.zeros(384, dtype=np.float32)
            text_bytes = text.encode("utf-8")
            for b in text_bytes:
                vec[b % 384] += 1.0
            for i in range(len(text_bytes) - 1):
                h = (text_bytes[i] * 31 + text_bytes[i+1]) % 384
                vec[h] += 0.7
            norm = float(np.linalg.norm(vec))
            if norm > 0:
                vec /= norm
            result.append(vec.tolist())
        return result

def search(query, top_k=5):
    client = chromadb.PersistentClient(
        path="/var/www/ebook/rag_db",
        settings=Settings(anonymized_telemetry=False)
    )
    collection = client.get_collection("junius_memory", embedding_function=LightEmbedding())
    results = collection.query(query_texts=[query], n_results=top_k)
    output = []
    for i, doc in enumerate(results["documents"][0]):
        meta = results["metadatas"][0][i]
        dist = results["distances"][0][i] if results["distances"] else 0
        output.append({
            "score": round(1 - dist, 4),
            "content": doc[:300],
            "source": meta["source"],
            "category": meta["category"]
        })
    return output

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python3 rag_query_chroma.py '查询' [top_k]")
        sys.exit(1)
    q = sys.argv[1]
    k = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    print(json.dumps(search(q, k), ensure_ascii=False, indent=2))
