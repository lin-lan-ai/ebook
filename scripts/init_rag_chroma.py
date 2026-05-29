#!/usr/bin/env python3
"""
ChromaDB RAG 知识库 — 初始化
全量重建，扫描所有 .md 文件 + 注入复盘教训
"""
import os
import re
import json
import hashlib
from pathlib import Path
import chromadb
from chromadb.config import Settings

DB_DIR = "/var/www/ebook/rag_db"
os.makedirs(DB_DIR, exist_ok=True)

# ========================
# 1. 收集所有 .md 文件
# ========================

md_files = set()
for base in ["/root/.openclaw/workspace", "/var/www/caiziyou", "/var/www/ebook"]:
    for f in Path(base).rglob("*.md"):
        p = str(f.resolve())
        excludes = ["node_modules", ".git", "venv", "worktrees", "rag_db"]
        if any(x in p for x in excludes):
            continue
        md_files.add(p)

md_files = sorted(md_files)
print(f"📄 找到 {len(md_files)} 个 .md 文件:")
for f in md_files:
    print(f"   {f}")

# ========================
# 2. 提取知识片段
# ========================

def extract_sections(text, fpath):
    """从 markdown 中提取段落"""
    fragments = []
    filename = os.path.basename(fpath)

    if "MEMORY.md" in fpath or filename.startswith("20"):
        cat = "memory"
    elif "AGENTS.md" in fpath:
        cat = "identity"
    elif "SOUL.md" in fpath:
        cat = "soul"
    elif "ERRORS.md" in fpath:
        cat = "errors"
    elif "SKILL.md" in fpath:
        cat = "skill"
    elif "README" in fpath:
        cat = "readme"
    else:
        cat = "general"

    sections = re.split(r'\n## |\n### ', text)
    for sec in sections:
        sec = sec.strip()
        if len(sec) < 30:
            continue
        fragments.append({
            "content": sec,
            "metadata": {
                "source": fpath,
                "category": cat,
                "tags": cat,
                "filename": filename
            }
        })
    return fragments

all_fragments = []
for fpath in md_files:
    try:
        text = open(fpath, "r", encoding="utf-8", errors="replace").read()
        frags = extract_sections(text, fpath)
        all_fragments.extend(frags)
    except Exception as e:
        print(f"   ⚠️ 跳过 {fpath}: {e}")

# ========================
# 3. 注入复盘教训
# ========================

lessons = [
    ("JS 按钮无响应 = HTTPS 页面混合内容阻塞 + 函数放 </script> 标签外。函数必须在 <script> 标签内定义。", "教训", "lesson"),
    ("JS 事件绑定不能分散绑定：onclick = 会覆盖之前对同一元素的绑定。侧边栏/导航类组件应统一在一个函数内管理所有 tab 切换。", "教训", "lesson"),
    ("改了就要验证：每次修改后必须手动测试（刷新页面点击），不能只看语法检查。", "教训", "lesson"),
    ("改结构前先备份，然后逐个部分改、逐个验证。HTML 结构 + CSS + JS 三者联动，不能一次全改完才看效果。", "教训", "lesson"),
    ("改结构前必须列 DOM 依赖清单：搜出所有 getElementById() 和 querySelector() 调用，确认每个元素改后仍存在。", "教训", "lesson"),
    ("外部 JS 文件可能有两个版本：/var/www/caiziyou/public/ 和 /var/www/caiziyou/ 各存一份。页面引用的是 /public/ 下的版本。", "教训", "lesson"),
    ("改动后用 Playwright 自动化测试 + php -l 语法检查，不能只看手敲测试。", "教训", "lesson"),
    ("复杂改动先讲方案：涉及布局重构时先讲清楚改什么怎么改，等确认后再动手。", "教训", "lesson"),
    ("删 HTML 元素时要同步清 JS 引用。所有 getElementById 调用必须配 if (el) 检查（nil-safe）。", "教训", "lesson"),
    ("全局 JS（IIFE 外）必须 nil-safe：非函数内的 document.getElementById('xxx').style... 是定时炸弹。", "教训", "lesson"),
    ("菜籽游 cziyo.club: PHP+Flask 混合架构,Nginx 反代。数据库 caiziyou_community_db。Flask 5000端口。", "项目", "project"),
    ("主人 Junius，QQ 联系主通道、飞书备用。服务器 154.64.255.112 香港，宝塔面板管理。", "主人", "project"),
    ("做事原则: 执行前先问、先备份再生产、写完就记记忆、安静比废话好、可逆操作>不可逆。", "原则", "project"),
    ("DeepSeek API 可用。备用模型: 宝塔 qwen3.5-plus。cc-switch 管理 Claude Code 模型切换。", "模型", "project"),
    ("mihomo 代理 v1.19.25，7890/7891端口。配置 /etc/mihomo/config.yaml。订阅: dash.xn--cp3a08l.com。", "代理", "project"),
    ("GPT-5.4 中转站 api.airlongdian.fun (AirKey AI API Gateway)，支持 /v1/messages 和 /v1/chat/completions。余额不足。", "模型", "project"),
    ("OpenAI API key 通过 QQ 发可能被截断/格式损坏。建议用 base64 编码或分段发送。", "教训", "lesson"),
    ("香港服务器直连 OpenAI 403 地区限制。需走代理（mihomo/clash）中转出日本/美国出口。", "教训", "network"),
]

for content, tag, cat in lessons:
    all_fragments.append({
        "content": content,
        "metadata": {
            "source": "manual/injected",
            "category": cat,
            "tags": tag,
            "filename": "_lessons"
        }
    })

print(f"\n📝 共提取 {len(all_fragments)} 条知识片段（含 {len(lessons)} 条注入教训）")

# ========================
# 4. 写入 ChromaDB
# ========================

print("\n🔨 写入 ChromaDB...")

# 使用持久化存储 + 最小资源模式
client = chromadb.PersistentClient(
    path=DB_DIR,
    settings=Settings(
        anonymized_telemetry=False,
        allow_reset=True,
        is_persistent=True
    )
)

# 重置已有 collection
try:
    client.delete_collection("junius_memory")
except:
    pass

collection = client.create_collection(
    name="junius_memory",
    metadata={"hnsw:space": "cosine"}  # 余弦相似度
)

# 批量写入（ChromaDB 支持批量）
batch_size = 100
ids = []
documents = []
metadatas = []

for i, frag in enumerate(all_fragments):
    uid = hashlib.md5(frag["content"].encode()).hexdigest()[:12]
    ids.append(uid)
    documents.append(frag["content"])
    metadatas.append(frag["metadata"])

    if len(ids) >= batch_size:
        collection.add(ids=ids, documents=documents, metadatas=metadatas)
        ids, documents, metadatas = [], [], []

# 最后一批
if ids:
    collection.add(ids=ids, documents=documents, metadatas=metadatas)

count = collection.count()
print(f"\n✅ ChromaDB 知识库就绪！")
print(f"   Location: {DB_DIR}")
print(f"   Collection: junius_memory")
print(f("   Total entries: {count}"))
print(f"   Embedding: chromadb 内置默认 (all-MiniLM-L6-v2 via onnx)")
