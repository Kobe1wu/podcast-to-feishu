"""
Markdown 渲染验证脚本（生成保留文档，供人工目视确认）

用途：验证「官方 Markdown→Block 转换 + 写入」链路在真实播客笔记内容上
是否渲染正确。与 diagnose.py 的区别：
  - diagnose.py 跑完即删除测试文档，用于自动化自检；
  - 本脚本保留文档，并把链接推送给你，方便你亲眼确认格式效果。

用法：GitHub Actions 手动触发 workflow，mode 选 verify；
     或本地执行：python src/verify_render.py
"""
import os
import sys
import json
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import requests
from feishu_writer import FeishuClient, BASE_URL

# 模拟真实播客笔记：覆盖 summarizer.py 的输出格式 + 各类行内/块级语法
SAMPLE_NOTE = """## 本期概要

本期讨论 **AI 工作流自动化** 的落地路径，嘉宾分享了三个可复用的实践。
核心结论是：先固化高频流程，再考虑工具选型。

## 核心观点

- **观点一**：工具不是瓶颈，流程定义才是。嘉宾用两周时间验证了这一点。
- **观点二**：缓存命中率直接决定成本结构，*缓存命中* 比未命中便宜约 50 倍。
- 观点三：自动化要留人工兜底通道，避免失败时静默丢数据。
- 观点四：~~早期方案~~ 已被替换为更简单的实现。

## 关键金句

> 【嘉宾】"先把手工流程跑通，再谈自动化。"

> 【主持人】"成本优化的关键是缓存，不是换模型。"

## 思维启发

1. 优先固化每周重复 3 次以上的流程
2. 给自动化加失败告警，不要假设它永远成功
3. 用 ~~复杂方案~~ 之前先试最笨的办法

## 延伸信息

- 提到的工具：`Claude Code`、`GitHub Actions`
- 参考文档：[飞书开放平台](https://open.feishu.cn)
- 涉及的仓库：Kobe1wu/podcast-to-feishu

---

### 附：格式覆盖说明

本段用于确认 **粗体**、*斜体*、~~删除线~~、`行内代码`、[链接](https://open.feishu.cn)
与多级标题、有序/无序列表、引用、分隔线均已正确渲染。
"""

CONTENT_KEYS = ("text", "heading1", "heading2", "heading3", "heading4",
                "heading5", "bullet", "ordered", "quote", "code", "todo")

TYPE_NAMES = {
    2: "文本", 3: "H1", 4: "H2", 5: "H3", 6: "H4", 7: "H5",
    12: "无序", 13: "有序", 14: "代码", 15: "引用", 17: "待办", 22: "分隔线", 31: "表格",
}


def dump_doc(client, doc_id):
    """读回文档并打印每个块的类型、文本与行内样式，便于目视确认。"""
    print("\n" + "=" * 70)
    print("文档实际渲染内容（读回）")
    print("=" * 70)
    try:
        r = requests.get(f"{BASE_URL}/docx/v1/documents/{doc_id}/blocks?page_size=200",
                         headers=client._headers(), timeout=30)
        d = r.json()
    except Exception as e:
        print(f"  ! 读回失败: {e}")
        return 0, 0

    items = (d.get("data") or {}).get("items") or []
    leftover = 0
    styled_total = 0
    shown = 0

    for b in items:
        bt = b.get("block_type")
        if bt == 1:  # page 根块
            continue
        parts = []
        for key in CONTENT_KEYS:
            body = b.get(key)
            if not isinstance(body, dict):
                continue
            for el in body.get("elements") or []:
                run = el.get("text_run") or {}
                content = run.get("content") or ""
                style = run.get("text_element_style") or {}
                marks = []
                if style.get("bold"):
                    marks.append("粗")
                if style.get("italic"):
                    marks.append("斜")
                if style.get("strikethrough"):
                    marks.append("删")
                if style.get("inline_code"):
                    marks.append("码")
                if style.get("link"):
                    marks.append("链")
                # 行内代码内的内容按 Markdown 规范不再解析，其中的 * / ~~ 属正常保留，
                # 因此不计入"残留标记"（否则会误判为渲染失败）。
                if not style.get("inline_code"):
                    leftover += content.count("**") + content.count("~~") + content.count("`")
                if marks:
                    styled_total += 1
                parts.append(f"[{'/'.join(marks)}]{content}" if marks else content)

        text = "".join(parts)
        if not text.strip() and bt != 22:
            continue
        name = TYPE_NAMES.get(bt, f"type{bt}")
        print(f"  {name:5s} | {text[:100]}")
        shown += 1

    print("=" * 70)
    print(f"共 {shown} 个可见块; 应用行内样式 {styled_total} 处; 残留 Markdown 标记 {leftover} 处")
    return styled_total, leftover


def main():
    print("=" * 70)
    print("Markdown 渲染验证 —— 生成保留文档供目视确认")
    print("=" * 70)

    try:
        client = FeishuClient()
    except Exception as e:
        print(f"[致命] 无法初始化飞书客户端: {e}")
        return 1

    title = "格式验证-可删除"
    try:
        doc_id = client.create_document(title)
    except Exception as e:
        print(f"[致命] 创建文档失败: {e}")
        return 1

    link = f"https://bytedance.feishu.cn/docx/{doc_id}"
    print(f"  文档链接: {link}")

    try:
        client.write_markdown(doc_id, SAMPLE_NOTE)
    except Exception as e:
        print(f"  ✗ 写入失败: {e}")
        return 1

    client.set_public_sharing(doc_id)
    open_id = (os.environ.get("FEISHU_USER_OPEN_ID") or "").strip()
    if open_id:
        client.add_collaborator(doc_id, open_id)

    time.sleep(2)
    styled, leftover = dump_doc(client, doc_id)

    if open_id:
        client.send_message(open_id, "格式验证文档（可删除）", link)

    print("\n" + "=" * 70)
    print("验证结论")
    print("=" * 70)
    ok = leftover == 0 and styled > 0
    if ok:
        print(f"✓ 渲染正确：行内样式 {styled} 处已应用，残留 Markdown 标记 0 处")
        print("  → 请打开上面的链接目视确认，粗体/斜体/代码/链接应为真实样式")
    elif leftover:
        print(f"✗ 仍有 {leftover} 处 Markdown 标记残留，格式未正确渲染")
    else:
        print("△ 未检测到行内样式，请打开链接目视确认")
    print(f"\n文档已保留（未删除），确认后可手动删除：{link}")
    print("=" * 70)

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
