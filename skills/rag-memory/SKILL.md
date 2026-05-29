# RAG Memory Skill - Junius 私有知识库

## 概述
基于 FAISS 的本地向量检索知识库。包含所有项目的文档、每日记忆、复盘教训、配置信息。

## 数据位置
- 向量索引: `/var/www/ebook/rag_db/vectors.faiss`
- 元数据: `/var/www/ebook/rag_db/metadata.pkl`
- 当前条目: 234 条

## 使用方法

### 查询知识库
python3 /var/www/ebook/scripts/rag_query.py "你的查询" [top_k]

返回 JSON 数组，每条包含 score, source, category, tags, content, id。

### 刷新索引（全量重建）
python3 /var/www/ebook/scripts/init_rag.py

### 增量注入新知识
python3 /var/www/ebook/scripts/inject_knowledge.py --content "知识内容" --tags "标签" --source "来源" --category "分类"

### 适用场景
- 查询项目文档和配置
- 检索复盘教训
- 找之前的修复经验
- 确认 API 地址、端口、密码位置
- 查看项目状态和进度

## Embedding
简单字符级 N-gram 哈希（768维），不依赖外部模型。
