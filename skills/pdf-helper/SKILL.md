# PDF Helper Skill

## 概述
读写和操作 PDF 文件的技能。基于 Python 生态（PyMuPDF/pdfplumber/reportlab）。

## 前置条件
```bash
pip3 install PyMuPDF pdfplumber reportlab Pillow --break-system-packages
```

## 可用操作

### 1. 读取 PDF 文本
```python
import fitz
doc = fitz.open("文件.pdf")
for page in doc:
    print(page.get_text())
```

### 2. 提取表格
```python
import pdfplumber
with pdfplumber.open("文件.pdf") as pdf:
    for page in pdf.pages:
        for table in page.extract_tables():
            for row in table:
                print(row)
```

### 3. 生成 PDF
```python
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

c = canvas.Canvas("输出.pdf", pagesize=A4)
c.drawString(100, 750, "Hello World")
c.save()
```

### 4. 合并/拆分 PDF
```python
import fitz
# 合并
result = fitz.open()
for f in ["a.pdf", "b.pdf"]:
    with fitz.open(f) as doc:
        result.insert_pdf(doc)
result.save("合并.pdf")

# 拆分
with fitz.open("源.pdf") as doc:
    for i in range(len(doc)):
        with fitz.open() as new:
            new.insert_pdf(doc, from_page=i, to_page=i)
            new.save(f"page_{i+1}.pdf")
```

## 元数据管理
```python
import fitz
with fitz.open("文件.pdf") as doc:
    meta = doc.metadata
```

## 图片提取
```python
import fitz
with fitz.open("文件.pdf") as doc:
    for page_num in range(len(doc)):
        for img in doc[page_num].get_images():
            xref = img[0]
            pix = fitz.Pixmap(doc, xref)
            pix.save(f"img_page{page_num}_{xref}.png")
```

## 批量 Markdown → PDF（电子书生成）
```python
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

doc = SimpleDocTemplate("电子书.pdf", pagesize=A4)
styles = getSampleStyleSheet()
story = [Paragraph("第一章", styles['Heading1']),
         Paragraph("内容...", styles['Normal'])]
doc.build(story)
```
