#!/usr/bin/env python3
"""
初始化 Junius 私有的 RAG 知识库 (FAISS + 简单 TF-IDF / 向量混合)
- 读取所有项目的 .md 文件
- 建立向量索引
- 用于我（Junius AI）和 Claude Code 的知识检索
"""

import os
import json
import re
import pickle
import hashlib
import numpy as np
from pathlib import Path

DB_DIR = "/var/www/ebook/rag_db"
os.makedirs(DB_DIR, exist_ok=True)

# ========================
# 1. 收集所有 .md 文件
# ========================

md_files = set()

# 工作区记忆
for f in Path("/root/.openclaw/workspace").rglob("*.md"):
    if "node_modules" in str(f) or ".git" in str(f):
        continue
    md_files.add(str(f.resolve()))

# 菜籽游项目（排除 venv 和 worktrees）
for f in Path("/var/www/caiziyou").rglob("*.md"):
    p = str(f)
    if "venv" in p or ".git" in p or "worktrees" in p or "node_modules" in p:
        continue
    md_files.add(p)

# 电子书项目
for f in Path("/var/www/ebook").rglob("*.md"):
    p = str(f)
    if ".git" in p or "rag_db" in p:
        continue
    md_files.add(p)

# 整理排序
md_files = sorted(md_files)
print(f"📄 找到 {len(md_files)} 个 .md 文件:")
for f in md_files:
    print(f"   {f}")

print()

# ========================
# 2. 提取记忆条目
# ========================

class Memo:
    def __init__(self, source, content, tags=None, category="general"):
        self.source = source
        self.content = content
        self.tags = tags or []
        self.category = category
        self.id = hashlib.md5(content.encode()).hexdigest()[:12]

all_memos = []

for fpath in md_files:
    try:
        text = open(fpath, "r", encoding="utf-8", errors="replace").read()
    except:
        continue

    filename = os.path.basename(fpath)

    # 按文件类型提取分类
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

    # 提取段落（按 ## 标题或空行分割）
    sections = re.split(r'\n## |\n### ', text)
    for sec in sections:
        sec = sec.strip()
        if len(sec) < 30:
            continue
        all_memos.append(Memo(
            source=fpath,
            content=sec,
            category=cat,
            tags=[cat, filename]
        ))

print(f"📝 共提取 {len(all_memos)} 条记忆片段")

# ========================
# 3. 添加复盘教训（显式注入）
# ========================

lessons = [
    # 菜籽游修复教训
    Memo("/root/.openclaw/workspace/MEMORY.md",
         "JS 按钮无响应 = HTTPS 页面混合内容阻塞 + 函数放 </script> 标签外。函数必须在 <script> 标签内定义。",
         ["教训", "js", "菜籽游", "caiziyou"], "lesson"),
    Memo("/root/.openclaw/workspace/MEMORY.md",
         "JS 事件绑定不能分散绑定：onclick = 会覆盖之前对同一元素的绑定。侧边栏/导航类组件应统一在一个函数内管理所有 tab 切换。",
         ["教训", "js", "event-binding"], "lesson"),
    Memo("/root/.openclaw/workspace/MEMORY.md",
         "改了就要验证：每次修改后必须手动测试（刷新页面点击），不能只看语法检查。",
         ["教训", "workflow"], "lesson"),
    Memo("/root/.openclaw/workspace/MEMORY.md",
         "改结构前先备份，然后逐个部分改、逐个验证。HTML 结构 + CSS + JS 三者联动，不能一次全改完才看效果。",
         ["教训", "workflow"], "lesson"),
    Memo("/root/.openclaw/workspace/MEMORY.md",
         "改结构前必须列 DOM 依赖清单：搜出所有 getElementById('xxx') 和 querySelector('.xxx') 调用，确认每个元素改后仍存在。",
         ["教训", "js", "重构"], "lesson"),
    Memo("/root/.openclaw/workspace/MEMORY.md",
         "外部 JS 文件可能有两个版本：/var/www/caiziyou/public/ 和 /var/www/caiziyou/ 各存一份。页面引用的是 /public/ 下的版本。",
         ["教训", "js", "菜籽游", "caiziyou"], "lesson"),
    Memo("/root/.openclaw/workspace/MEMORY.md",
         "改动后用 Playwright 自动化测试 + php -l 语法检查，不能只看手敲测试。",
         ["教训", "testing"], "lesson"),
    Memo("/root/.openclaw/workspace/MEMORY.md",
         "复杂改动先讲方案：涉及布局重构时先讲清楚改什么怎么改，等确认后再动手。",
         ["教训", "workflow", "沟通"], "lesson"),
    Memo("/root/.openclaw/workspace/MEMORY.md",
         "删 HTML 元素时要同步清 JS 引用：重构时删了 id='xxx' 的元素，必须同步检查所有 JS 中对该 ID 的 getElementById 引用，要么删掉要么加 null guard。",
         ["教训", "js", "重构"], "lesson"),
    Memo("/root/.openclaw/workspace/MEMORY.md",
         "全局 JS（IIFE 外）必须 nil-safe：非函数内的 document.getElementById('xxx').style... 是定时炸弹，元素一旦不存在就阻断全部后续代码。所有 getElementById 调用必须配 if (el) 检查。",
         ["教训", "js", "安全"], "lesson"),

    # 项目信息
    Memo("/root/.openclaw/workspace/AGENTS.md",
         "菜籽游 cziyo.club: PHP+Flask 混合架构，Nginx 反向代理。数据库 caiziyou_community_db。Flask 在 5000 端口。",
         ["项目", "菜籽游", "caiziyou"], "project"),
    Memo("/root/.openclaw/workspace/AGENTS.md",
         "主人 Junius，QQ 联系主通道、飞书备用。服务器 154.64.255.112，香港，宝塔面板管理。",
         ["主人", "联系"], "project"),
    Memo("/root/.openclaw/workspace/AGENTS.md",
         "核心项目: 菜籽游(cziyo.club)、QQ 机器人、飞书通道、单片机对接、并行任务。",
         ["项目"], "project"),
    Memo("/root/.openclaw/workspace/AGENTS.md",
         "做事原则: 执行前先问、先备份再生产、写完就记记忆、安静比废话好、可逆操作>不可逆。",
         ["原则"], "project"),
    Memo("/root/.openclaw/workspace/AGENTS.md",
         "DeepSeek API 可用。备用模型: 宝塔 qwen3.5-plus。",
         ["模型", "API"], "project"),

    # 电子书项目
    Memo("/var/www/ebook/README.md",
         "电子书项目 /var/www/ebook。通过 Claude Code + obra/superpowers 生成。PDF Helper Skill 已注册。",
         ["电子书", "ebook", "项目"], "project"),

    # mihomo 代理
    Memo("/root/.openclaw/workspace/memory/2026-05-27.md",
         "mihomo 代理 v1.19.25 运行于 7890/7891 端口。配置在 /etc/mihomo/config.yaml。节点订阅源: dash.xn--cp3a08l.com。",
         ["代理", "mihomo", "网络"], "project"),
    Memo("/root/.openclaw/workspace/memory/2026-05-27.md",
         "GPT-5.4 中转站 api.airlongdian.fun (AirKey AI API Gateway)，支持 /v1/messages 和 /v1/chat/completions。余额不足 403。",
         ["模型", "API", "中转"], "project"),

    # cc-switch
    Memo("/root/.openclaw/workspace/memory/2026-05-27.md",
         "cc-switch v3.2.0 @aravhawk/cc-switch，配置在 /home/dev/.cc-switch/profiles/。profile: siliconflow(DeepSeek V4)、gpt54(GPT-5.4中转)。",
         ["工具", "cc-switch", "Claude Code"], "project"),
]

for l in lessons:
    all_memos.append(l)

print(f"📖 追加 {len(lessons)} 条显式教训/信息")
print(f"  总计: {len(all_memos)} 条")

# ========================
# 4. 构建向量索引 (FAISS)
# ========================

print("\n🔨 构建 FAISS 向量索引...")

# 用简单的 word-count 向量（字符级 N-gram 哈希）
# 避免加载大模型
def simple_embed(text, dim=768):
    """基于字符级 bigram 哈希的简单 embedding（确定性、轻量）"""
    vec = np.zeros(dim, dtype=np.float32)
    text_bytes = text.encode("utf-8")
    # unigram
    for b in text_bytes:
        vec[b % dim] += 1.0
    # bigram
    for i in range(len(text_bytes) - 1):
        h = (text_bytes[i] * 31 + text_bytes[i+1]) % dim
        vec[h] += 0.5
    # 归一化
    norm = np.linalg.norm(vec)
    if norm > 0:
        vec /= norm
    return vec

embeddings = np.zeros((len(all_memos), 768), dtype=np.float32)
for i, memo in enumerate(all_memos):
    embeddings[i] = simple_embed(memo.content)

import faiss
dimension = 768
index = faiss.IndexFlatIP(dimension)  # 内积（=余弦，因为向量已归一化）
index.add(embeddings)

faiss.write_index(index, f"{DB_DIR}/vectors.faiss")

# ========================
# 5. 保存元数据
# ========================

metadata = []
for m in all_memos:
    metadata.append({
        "id": m.id,
        "source": m.source,
        "content": m.content[:500],  # 截断保存节省空间
        "content_full": m.content,
        "tags": m.tags,
        "category": m.category
    })

with open(f"{DB_DIR}/metadata.pkl", "wb") as f:
    pickle.dump(metadata, f)

# 写入 JSON（方便非 Python 环境读取）
with open(f"{DB_DIR}/metadata.json", "w", encoding="utf-8") as f:
    json.dump(metadata, f, ensure_ascii=False, indent=1)

# 写入文件索引
with open(f"{DB_DIR}/file_index.txt", "w") as f:
    for fp in md_files:
        f.write(fp + "\n")

print(f"\n✅ RAG 知识库初始化完成！")
print(f"   向量索引: {DB_DIR}/vectors.faiss")
print(f"   元数据:   {DB_DIR}/metadata.pkl / metadata.json")
print(f"   文件索引: {DB_DIR}/file_index.txt")
print(f"   条目数:   {len(metadata)}")
print(f"   向量维度: 768")
