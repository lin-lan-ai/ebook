#!/usr/bin/env python3
"""
RAG 知识库查询接口
用法: python3 rag_query.py "你的问题" [top_k]
输出 JSON 格式检索结果
"""
import sys
import json
import pickle
import numpy as np
import faiss

DB_DIR = "/var/www/ebook/rag_db"

def simple_embed(text, dim=768):
    vec = np.zeros(dim, dtype=np.float32)
    text_bytes = text.encode("utf-8")
    for b in text_bytes:
        vec[b % dim] += 1.0
    for i in range(len(text_bytes) - 1):
        h = (text_bytes[i] * 31 + text_bytes[i+1]) % dim
        vec[h] += 0.5
    norm = np.linalg.norm(vec)
    if norm > 0:
        vec /= norm
    return vec

def search(query, top_k=5):
    index = faiss.read_index(f"{DB_DIR}/vectors.faiss")
    with open(f"{DB_DIR}/metadata.pkl", "rb") as f:
        metadata = pickle.load(f)
    
    q_vec = simple_embed(query).reshape(1, -1)
    scores, indices = index.search(q_vec, min(top_k, len(metadata)))
    
    results = []
    for i, idx in enumerate(indices[0]):
        m = metadata[idx]
        results.append({
            "score": float(scores[0][i]),
            "source": m["source"],
            "category": m["category"],
            "tags": m["tags"],
            "content": m["content"][:300],
            "id": m["id"]
        })
    return results

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python3 rag_query.py '查询内容' [top_k]")
        sys.exit(1)
    
    query = sys.argv[1]
    top_k = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    results = search(query, top_k)
    print(json.dumps(results, ensure_ascii=False, indent=2))
