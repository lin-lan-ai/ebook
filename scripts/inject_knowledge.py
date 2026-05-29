#!/usr/bin/env python3
"""
增量注入新知识到 RAG 知识库

用法:
  # 手动注入一条
  python3 scripts/inject_knowledge.py \\
    --content "修复了登录页的 XSS 漏洞：对 username 字段做了 htmlspecialchars" \\
    --tags "教训,安全,xss" \\
    --source "2026-05-27.md" \\
    --category "lesson"

  # 从文件注入（txt/md）
  python3 scripts/inject_knowledge.py --file /path/to/file.md

  # 刷新索引（全量重建，当有大量新 .md 文件时）
  python3 scripts/init_rag.py
"""
import sys
import os
import json
import pickle
import hashlib
import re
import argparse
import numpy as np
import faiss

DB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "rag_db")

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

def load_db():
    """加载现有索引和元数据，如果不存在则返回空"""
    try:
        index = faiss.read_index(os.path.join(DB_DIR, "vectors.faiss"))
        with open(os.path.join(DB_DIR, "metadata.pkl"), "rb") as f:
            metadata = pickle.load(f)
        return index, metadata
    except:
        return None, []

def save_db(index, metadata):
    faiss.write_index(index, os.path.join(DB_DIR, "vectors.faiss"))
    with open(os.path.join(DB_DIR, "metadata.pkl"), "wb") as f:
        pickle.dump(metadata, f)
    with open(os.path.join(DB_DIR, "metadata.json"), "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=1)

def add_knowledge(content, tags=None, source="manual", category="general"):
    """追加一条知识到索引"""
    index, metadata = load_db()
    if index is None:
        print("❌ 数据库不存在，请先运行 init_rag.py")
        return False

    memo_id = hashlib.md5(content.encode()).hexdigest()[:12]

    # 检查重复
    for m in metadata:
        if m["id"] == memo_id:
            print(f"⏭️  已存在相同条目: {memo_id}")
            return False

    vec = simple_embed(content).reshape(1, -1)
    index.add(vec)

    entry = {
        "id": memo_id,
        "source": source,
        "content": content[:500],
        "content_full": content,
        "tags": [t.strip() for t in (tags or "").split(",") if t.strip()],
        "category": category
    }
    metadata.append(entry)
    save_db(index, metadata)
    print(f"✅ 已注入: [{category}] {memo_id} — {content[:80]}...")
    return True

def add_markdown_file(filepath):
    """从 .md 文件提取所有段落并注入"""
    if not os.path.exists(filepath):
        print(f"❌ 文件不存在: {filepath}")
        return False

    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()

    filename = os.path.basename(filepath)
    sections = re.split(r'\n## |\n### ', text)

    count = 0
    for sec in sections:
        sec = sec.strip()
        if len(sec) < 30:
            continue
        if add_knowledge(sec, source=filepath, tags=filename, category="injected"):
            count += 1
    print(f"\n📝 从 {filepath} 注入了 {count} 条知识")
    return count > 0

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="RAG 知识库增量注入")
    parser.add_argument("--content", help="直接写入的知识内容")
    parser.add_argument("--tags", default="", help="标签，逗号分隔")
    parser.add_argument("--source", default="manual", help="来源")
    parser.add_argument("--category", default="general", help="分类")
    parser.add_argument("--file", help="从文件导入")
    parser.add_argument("--list", action="store_true", help="列出当前分类统计")

    args = parser.parse_args()

    if args.file:
        add_markdown_file(args.file)
    elif args.content:
        add_knowledge(args.content, args.tags, args.source, args.category)
    elif args.list:
        index, metadata = load_db()
        cats = {}
        for m in metadata:
            c = m["category"]
            cats[c] = cats.get(c, 0) + 1
        print(f"📊 知识库统计: 共 {len(metadata)} 条")
        for c, n in sorted(cats.items(), key=lambda x: -x[1]):
            print(f"   {c}: {n} 条")
    else:
        parser.print_help()
