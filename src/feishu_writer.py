"""
飞书文档写入模块
创建文档后自动设置共享权限，文档直接出现在你的飞书里

内容写入采用飞书官方 Markdown→Block 转换接口（/docx/v1/documents/blocks/convert），
由飞书服务端原生解析 Markdown，行内格式（**粗体**、*斜体*、`代码`、~~删除线~~、[链接](url)）
与块级结构（多级标题、列表、引用、代码块、表格、待办）均可正确渲染。
转换不可用时自动回退到内置的手写解析器，保证文档仍能生成。
"""
import json
import os
import re
import requests
import time


BASE_URL = "https://open.feishu.cn/open-apis"

# 飞书 block_type 正确值
# 2=Text, 3=Heading1, 4=Heading2, 5=Heading3
# 12=Bullet, 13=Ordered, 15=Quote, 22=Divider
BLOCK_TEXT = 2
BLOCK_H1 = 3
BLOCK_H2 = 4
BLOCK_H3 = 5
BLOCK_BULLET = 12
BLOCK_ORDERED = 13
BLOCK_QUOTE = 15
BLOCK_DIVIDER = 22

# 官方转换接口单次内容上限 10485760 字符；留出余量按 200 万字符分片
CONVERT_MAX_CHARS = 2_000_000

# descendants 接口单次最多插入 1000 块；留余量按 800 一批
DESCENDANTS_BATCH = 800


class FeishuClient:

    def __init__(self, app_id=None, app_secret=None):
        self.app_id = app_id or os.environ.get("FEISHU_APP_ID")
        self.app_secret = app_secret or os.environ.get("FEISHU_APP_SECRET")
        if not self.app_id or not self.app_secret:
            raise ValueError("请设置 FEISHU_APP_ID 和 FEISHU_APP_SECRET")
        self._token = None
        self._token_expire = 0

    def _get_token(self):
        if self._token and time.time() < self._token_expire - 60:
            return self._token
        resp = requests.post(f"{BASE_URL}/auth/v3/tenant_access_token/internal", json={
            "app_id": self.app_id, "app_secret": self.app_secret,
        })
        data = resp.json()
        if data.get("code") != 0:
            raise Exception(f"获取 Token 失败: {data}")
        self._token = data["tenant_access_token"]
        self._token_expire = time.time() + data.get("expire", 7200)
        return self._token

    def _headers(self):
        return {"Authorization": f"Bearer {self._get_token()}", "Content-Type": "application/json"}

    def create_document(self, title):
        resp = requests.post(f"{BASE_URL}/docx/v1/documents", headers=self._headers(), json={"title": title})
        data = resp.json()
        if data.get("code") != 0:
            raise Exception(f"创建文档失败: {data}")
        doc_id = data["data"]["document"]["document_id"]
        print(f"  [飞书] 文档创建成功: {title}")
        return doc_id

    def set_public_sharing(self, doc_id):
        """设置文档为组织内可编辑，自动出现在你的飞书里且你拥有编辑权限"""
        url = f"{BASE_URL}/drive/v1/permissions/{doc_id}/public?type=docx"
        resp = requests.patch(url, headers=self._headers(), json={
            "link_share_entity": "tenant_editable",
            "external_access_entity": "closed",
        })
        data = resp.json()
        if data.get("code") != 0:
            print(f"  [飞书][警告] 设置共享权限失败: code={data.get('code')} msg={data.get('msg')}")
            return False
        print(f"  [飞书] 已设置组织内可编辑，文档将出现在你的飞书里并可编辑")
        return True

    def _verify_collaborator(self, doc_id, open_id):
        """查询协作者列表，确认 open_id 确实被加进去了（不靠返回值盲信）。

        注意：飞书权限变更可能是异步生效的，所以这里会延时重试几次，
        并把原始响应片段打出来，便于区分『真的没加上』和『查太快/分页导致误报』。
        """
        url = f"{BASE_URL}/drive/v1/permissions/{doc_id}/members?type=docx&page_size=100"
        last_summary = "未知"
        for attempt in range(1, 4):
            if attempt > 1:
                time.sleep(3)
            try:
                resp = requests.get(url, headers=self._headers())
                data = resp.json()
                if data.get("code") != 0:
                    last_summary = f"查询失败 code={data.get('code')} msg={data.get('msg')}"
                    print(f"  [飞书] 协作者校验(第{attempt}次): {last_summary}")
                    continue
                payload = data.get("data") or {}
                # 注意：飞书该接口返回的是 items（不是 members），此前读错字段导致一直误报"0 个协作者"
                items = payload.get("items")
                if items is None:
                    items = payload.get("members", [])
                hit = any(m.get("member_id") == open_id for m in items)
                last_summary = f"共 {len(items)} 个协作者，{'命中 ✓' if hit else '未命中'}"
                print(f"  [飞书] 协作者校验(第{attempt}次): {last_summary}")
                if attempt == 1:
                    # 首次打印原始响应片段，便于定位是接口语义问题还是真的没加上
                    print(f"  [飞书] 原始响应: {str(data)[:400]}")
                if hit:
                    return True
            except Exception as e:
                last_summary = f"异常 {type(e).__name__}: {e}"
                print(f"  [飞书] 协作者校验(第{attempt}次): {last_summary}")

        print(f"  [飞书] ★3 次查询均未见到该 open_id★（{last_summary}）")
        return False

    def add_collaborator(self, doc_id, open_id, perm="full_access"):
        """把你本人加为文档协作者（按 open_id），文档进入“与我共享”并推送通知，
        这样手机端飞书无需复制链接即可直接看到/打开。

        失败会重试一次，成功后主动查询协作者列表做校验——不再静默吞掉错误。
        返回 True/False 便于调用方和自检脚本判断。"""
        open_id = (open_id or "").strip()
        if not open_id:
            print("  [飞书][严重] open_id 为空，无法添加协作者 —— "
                  "文档不会出现在你的飞书『与我共享』，手机端必须先手动打开链接一次才能看到。")
            return False

        url = f"{BASE_URL}/drive/v1/permissions/{doc_id}/members?type=docx&need_notification=true"
        last_err = None
        for attempt in range(1, 3):
            try:
                resp = requests.post(url, headers=self._headers(), json={
                    "member_type": "openid",
                    "member_id": open_id,
                    "perm": perm,
                })
                data = resp.json()
                if data.get("code") == 0:
                    print(f"  [飞书] 已把你加为协作者（open_id {open_id[:8]}…），文档将出现在你的飞书里")
                    return self._verify_collaborator(doc_id, open_id)
                last_err = f"code={data.get('code')} msg={data.get('msg')}"
            except Exception as e:
                last_err = f"异常 {type(e).__name__}: {e}"
            print(f"  [飞书] 添加协作者第 {attempt} 次失败: {last_err}")
            if attempt < 2:
                time.sleep(2)

        print(f"  [飞书][严重] 添加协作者最终失败: {last_err} —— "
              f"手机端飞书看不到该文档，需手动打开链接一次才会出现")
        return False

    def send_message(self, open_id, title, doc_link, podcast_name=""):
        """用机器人给你发一条消息（含文档链接）。

        为什么需要它：文档设了『组织内可编辑』，你的权限来自组织而非『某人分享给我』，
        飞书未必会把它列进『与我共享』——这正是"必须先在浏览器打开一次才看得到"的原因。
        主动发消息可以保证手机端一定收到通知、点开即是文档，是最可靠的兜底。
        若应用未开通 im:message 权限会失败，但不影响文档本身。"""
        open_id = (open_id or "").strip()
        if not open_id:
            print("  [飞书] open_id 为空，跳过消息推送")
            return False

        url = f"{BASE_URL}/im/v1/messages?receive_id_type=open_id"
        lines = [f"新播客笔记：{title}"]
        if podcast_name:
            lines.append(f"来自：{podcast_name}")
        lines.append(doc_link)
        try:
            resp = requests.post(url, headers=self._headers(), json={
                "receive_id": open_id,
                "msg_type": "text",
                "content": json.dumps({"text": "\n".join(lines)}),
            })
            data = resp.json()
            if data.get("code") == 0:
                print("  [飞书] 已通过机器人消息推送文档链接（手机端会收到通知，点开即达）")
                return True
            print(f"  [飞书] 消息推送失败: code={data.get('code')} msg={data.get('msg')}")
            print("        → 需在飞书开放平台给应用开通 im:message 权限并发布新版本；不影响文档本身。")
            return False
        except Exception as e:
            print(f"  [飞书] 消息推送异常: {type(e).__name__}: {e}")
            return False

    # ------------------------------------------------------------------
    # 官方 Markdown → Block 转换
    # ------------------------------------------------------------------

    def convert_markdown(self, markdown_text):
        """调用飞书官方接口把 Markdown 转为文档块。

        返回 (blocks, first_level_block_ids)。
        注意：data.blocks 的数组顺序不保证与文档顺序一致，必须按
        first_level_block_ids 重排，否则插入后内容顺序会错乱。
        """
        url = f"{BASE_URL}/docx/v1/documents/blocks/convert"
        resp = requests.post(url, headers=self._headers(), json={
            "content_type": "markdown",
            "content": markdown_text,
        })
        data = resp.json()
        if data.get("code") != 0:
            raise Exception(f"Markdown 转换失败: code={data.get('code')} msg={data.get('msg')}")

        payload = data.get("data") or {}
        blocks = payload.get("blocks") or []
        first_level_ids = payload.get("first_level_block_ids") or []

        # 按 first_level_block_ids 恢复顶层顺序（数组本身顺序不可靠）
        if first_level_ids:
            by_id = {b.get("block_id"): b for b in blocks if isinstance(b, dict)}
            ordered = [by_id[bid] for bid in first_level_ids if bid in by_id]
            # 未被列出的块不能丢，追加在后面以防内容缺失
            listed = set(first_level_ids)
            rest = [b for b in blocks
                    if isinstance(b, dict) and b.get("block_id") not in listed]
            blocks = ordered + rest

        return blocks, first_level_ids

    @staticmethod
    def _sanitize_blocks(blocks):
        """插入前清理只读字段。

        Table 块的 merge_info 是只读属性，传给 descendants 接口会直接报错，
        因此必须删除。parent_id 由服务端维护，传入可能冲突。
        """
        for block in blocks:
            if not isinstance(block, dict):
                continue
            table = block.get("table")
            if isinstance(table, dict) and "merge_info" in table:
                del table["merge_info"]
            block.pop("parent_id", None)
        return blocks

    @staticmethod
    def _build_descendant_payload(blocks, first_level_ids):
        """把转换结果整理成 descendants 接口要求的形状。

        自检三次实测踩坑后的结论：
        - 转换结果**不返回 children 字段**（恒为 None），父子关系只体现在 parent_id 上。
          因此必须先用 parent_id 反向重建 children，否则深层块（表格单元格等）会成为
          游离节点，descendants 接口判定结构非法。
        - block_id 必须是自己指定的临时 ID；转换返回的内部 UUID 会被拒绝
          （实测 code=1770001）。
        - parent_id / comment_ids 属转换接口内部产物，必须剔除。
        - 表格 merge_info 只读，必须删除。
        """
        by_id = {b.get("block_id"): b for b in blocks if isinstance(b, dict)}
        top_set = set(bid for bid in first_level_ids if bid in by_id)

        # 用 parent_id 反向重建 children（转换接口不给 children）
        children_map = {bid: [] for bid in by_id}
        for bid, block in by_id.items():
            pid = block.get("parent_id")
            if pid and pid in by_id and pid != bid:
                children_map[pid].append(bid)

        # 重新分配合规临时 ID
        id_map = {bid: f"tmp_block_{i}" for i, bid in enumerate(by_id.keys())}

        # 顶层块顺序以 first_level_block_ids 为准；其余块按 parent_id 挂载
        ordered_top = [bid for bid in first_level_ids if bid in by_id]

        cleaned = []
        emitted = set()

        def emit(bid):
            if bid in emitted or bid not in by_id:
                return
            emitted.add(bid)
            block = by_id[bid]
            item = {}
            for k, v in block.items():
                if k in ("block_id", "parent_id", "comment_ids", "children"):
                    continue
                item[k] = v
            table = item.get("table")
            if isinstance(table, dict):
                item["table"] = {k: v for k, v in table.items() if k != "merge_info"}
            item["block_id"] = id_map[bid]
            kids = children_map.get(bid) or []
            item["children"] = [id_map[c] for c in kids if c in id_map]
            cleaned.append(item)
            for c in kids:
                emit(c)

        for bid in ordered_top:
            emit(bid)
        # 兜底：未被顶层覆盖的块也输出，避免丢内容
        for bid in by_id:
            if bid not in emitted:
                emit(bid)

        new_top = [id_map[bid] for bid in ordered_top if bid in id_map]
        return cleaned, new_top

    def add_descendant_blocks(self, doc_id, blocks, first_level_ids):
        """把转换得到的块树插入文档。

        优先用 descendants 接口整棵子树写入；若接口拒绝（如 1770001），
        自动退回 children 接口逐块写入——该路径不依赖嵌套结构，稳当可靠，
        且同样保留 text_element_style 行内样式（粗体/斜体/代码/链接不丢）。
        返回成功插入的块数。
        """
        if not blocks:
            return 0

        url = f"{BASE_URL}/docx/v1/documents/{doc_id}/blocks/{doc_id}/descendant"
        by_id = {b.get("block_id"): b for b in blocks if isinstance(b, dict)}
        top_ids = [bid for bid in first_level_ids if bid in by_id]
        if not top_ids:
            print("  [飞书][警告] 无有效顶层块 ID，跳过插入")
            return 0

        descendants, children_id = self._build_descendant_payload(blocks, top_ids)
        try:
            resp = requests.post(
                url,
                headers=self._headers(),
                params={"document_revision_id": -1},
                json={"index": -1, "children_id": children_id, "descendants": descendants},
            )
            data = resp.json()
            if data.get("code") == 0:
                return len(children_id)
            print(f"  [飞书] descendants 插入失败: code={data.get('code')} msg={data.get('msg')}")
            print(f"        children_id={children_id[:5]} 块数={len(descendants)}")
            print("        → 改用 children 接口逐块写入（行内样式同样保留）")
        except Exception as e:
            print(f"  [飞书] descendants 插入异常: {type(e).__name__}: {e}")
            print("        → 改用 children 接口逐块写入")

        return self._insert_flat_blocks(doc_id, blocks, top_ids)

    def _insert_flat_blocks(self, doc_id, blocks, top_ids):
        """回退路径：用 children 接口按顺序逐批写入顶层块。

        跳过无法平层插入的块（表格及其单元格），避免接口报错。
        """
        by_id = {b.get("block_id"): b for b in blocks if isinstance(b, dict)}
        # 用 parent_id 找出属于表格子树的块（这些不能平层插入）
        table_ids = {bid for bid, b in by_id.items() if b.get("block_type") == 31}

        def is_inside_table(bid, depth=0):
            if depth > 20 or bid not in by_id:
                return False
            pid = by_id[bid].get("parent_id")
            if not pid or pid not in by_id:
                return False
            if pid in table_ids:
                return True
            return is_inside_table(pid, depth + 1)

        payload = []
        for bid in top_ids:
            block = by_id.get(bid)
            if not block:
                continue
            if bid in table_ids or is_inside_table(bid):
                continue
            item = {k: v for k, v in block.items()
                    if k not in ("block_id", "parent_id", "comment_ids", "children")}
            payload.append(item)

        if not payload:
            print("  [飞书][警告] 无可平层插入的块")
            return 0

        url = f"{BASE_URL}/docx/v1/documents/{doc_id}/blocks/{doc_id}/children"
        inserted = 0
        for i in range(0, len(payload), 50):
            batch = payload[i:i + 50]
            try:
                resp = requests.post(
                    url,
                    headers=self._headers(),
                    params={"document_revision_id": -1},
                    json={"index": -1, "children": batch},
                )
                data = resp.json()
                if data.get("code") != 0:
                    print(f"  [飞书] 平层写入失败(#{i}): code={data.get('code')} msg={data.get('msg')}")
                    continue
                inserted += len(batch)
            except Exception as e:
                print(f"  [飞书] 平层写入异常(#{i}): {type(e).__name__}: {e}")

        print(f"  [飞书] 平层写入完成: {inserted} 个块")
        return inserted

    @staticmethod
    def _collect_subtree(blocks, by_id, root_id):
        """从 root_id 出发收集整棵子树（含深层块）"""
        out = []
        seen = set()
        stack = [root_id]
        while stack:
            bid = stack.pop(0)
            if bid in seen or bid not in by_id:
                continue
            seen.add(bid)
            block = by_id[bid]
            out.append(block)
            for child_id in block.get("children") or []:
                if child_id not in seen:
                    stack.append(child_id)
        return out

    def write_markdown(self, doc_id, markdown_text):
        """把 Markdown 文本写入文档（走官方转换接口）。

        超长内容按 CONVERT_MAX_CHARS 分片分别转换并追加，避免触发接口上限。
        """
        if not markdown_text or not markdown_text.strip():
            return

        chunks = []
        if len(markdown_text) <= CONVERT_MAX_CHARS:
            chunks = [markdown_text]
        else:
            # 按段落边界切分，避免把表格/代码块拦腰截断
            remaining = markdown_text
            while remaining:
                if len(remaining) <= CONVERT_MAX_CHARS:
                    chunks.append(remaining)
                    break
                cut = remaining.rfind("\n\n", 0, CONVERT_MAX_CHARS)
                if cut <= 0:
                    cut = remaining.rfind("\n", 0, CONVERT_MAX_CHARS)
                if cut <= 0:
                    cut = CONVERT_MAX_CHARS
                chunks.append(remaining[:cut])
                remaining = remaining[cut:].lstrip("\n")

        total_blocks = 0
        for idx, chunk in enumerate(chunks, 1):
            blocks, first_level_ids = self.convert_markdown(chunk)
            n = self.add_descendant_blocks(doc_id, blocks, first_level_ids)
            total_blocks += n
            if len(chunks) > 1:
                print(f"  [飞书] 分片 {idx}/{len(chunks)} 写入 {n} 个顶层块")

        print(f"  [飞书] Markdown 已写入，共 {total_blocks} 个顶层块")

    # ------------------------------------------------------------------
    # 回退：手写解析器（仅在官方转换接口不可用时使用）
    # ------------------------------------------------------------------

    def _build_block(self, text, block_type):
        """构建飞书文档块"""
        if block_type == BLOCK_DIVIDER:
            return {"block_type": BLOCK_DIVIDER, "divider": {}}

        type_names = {
            BLOCK_TEXT: "text", BLOCK_H1: "heading1", BLOCK_H2: "heading2",
            BLOCK_H3: "heading3", BLOCK_BULLET: "bullet", BLOCK_ORDERED: "ordered",
            BLOCK_QUOTE: "quote",
        }
        key = type_names.get(block_type, "text")
        return {
            "block_type": block_type,
            key: {"elements": [{"text_run": {"content": text, "text_element_style": {}}}]}
        }

    def add_blocks(self, doc_id, parent_id, blocks):
        """批量添加块，每批最多50个"""
        if not blocks:
            return
        url = f"{BASE_URL}/docx/v1/documents/{doc_id}/blocks/{parent_id}/children"
        for i in range(0, len(blocks), 50):
            batch = blocks[i:i+50]
            children = [self._build_block(text, bt) for text, bt in batch]
            resp = requests.post(url, headers=self._headers(), json={"children": children})
            data = resp.json()
            if data.get("code") != 0:
                print(f"  [飞书] 写入块失败(#{i}): {data.get('msg', str(data)[:150])}")

    def _markdown_to_plain_blocks(self, summary_text):
        """回退用：极简 Markdown → 块列表（仅识别行首标记，不处理行内格式）"""
        blocks = []
        for line in summary_text.split("\n"):
            line = line.strip()
            if not line:
                continue
            if line.startswith("#### "):
                blocks.append((line[5:].strip(), BLOCK_H3))
            elif line.startswith("## ") or line.startswith("### "):
                blocks.append((line.split(" ", 1)[1].strip(), BLOCK_H2))
            elif line.startswith("# "):
                blocks.append((line.split(" ", 1)[1].strip(), BLOCK_H1))
            elif line in ("---", "***", "___"):
                blocks.append(("", BLOCK_DIVIDER))
            elif line.startswith("> "):
                blocks.append((line[2:].strip(), BLOCK_QUOTE))
            elif line.startswith("- ") or line.startswith("* "):
                blocks.append((line[2:].strip(), BLOCK_BULLET))
            else:
                m = re.match(r"^(\d{1,3})[.)]\s+(.*)$", line)
                if m:
                    blocks.append((m.group(2).strip(), BLOCK_ORDERED))
                else:
                    blocks.append((line, BLOCK_TEXT))
        return blocks

    # ------------------------------------------------------------------
    # 对外主入口
    # ------------------------------------------------------------------

    @staticmethod
    def _build_markdown(summary_text, full_transcript, podcast_name, episode_link):
        """把总结与文字稿拼成一份完整 Markdown，交给飞书原生解析。"""
        parts = []
        if podcast_name:
            parts.append(f"**来源播客**：{podcast_name}")
        if episode_link:
            parts.append(f"**原文链接**：[{episode_link}]({episode_link})")
        parts.append("---")
        if summary_text:
            parts.append(summary_text)

        if full_transcript:
            parts.append("## 完整文字稿")
            parts.append("---")
            # 按空行分段，避免超长单段触发飞书单段 10 万字符上限
            for para in re.split(r"\n{2,}", full_transcript):
                para = para.strip()
                if para:
                    parts.append(para)
        return "\n\n".join(parts)

    def write_podcast_note(self, title, summary_text, full_transcript=None,
                           podcast_name="", episode_link=""):
        doc_id = self.create_document(f"{podcast_name} - {title}")

        markdown = self._build_markdown(
            summary_text, full_transcript, podcast_name, episode_link
        )

        converted_ok = False
        try:
            self.write_markdown(doc_id, markdown)
            converted_ok = True
        except Exception as e:
            print(f"  [飞书][警告] 官方 Markdown 转换不可用: {type(e).__name__}: {e}")
            print("        → 回退到内置手写解析器（行内格式如 **粗体** 会原样显示）")
            print("        → 需在飞书开放平台开通『文本内容转换为云文档块』权限并发布新版本")

        if not converted_ok:
            blocks = []
            if podcast_name:
                blocks.append((f"来源播客: {podcast_name}", BLOCK_TEXT))
            if episode_link:
                blocks.append((f"原文链接: {episode_link}", BLOCK_TEXT))
            blocks.append(("", BLOCK_DIVIDER))
            blocks.extend(self._markdown_to_plain_blocks(summary_text))

            if full_transcript:
                blocks.append(("完整文字稿", BLOCK_H2))
                blocks.append(("", BLOCK_DIVIDER))
                for i in range(0, len(full_transcript), 4000):
                    chunk = full_transcript[i:i+4000]
                    if chunk.strip():
                        blocks.append((chunk, BLOCK_TEXT))

            print(f"  [飞书] 回退写入，总块数: {len(blocks)}")
            self.add_blocks(doc_id, doc_id, blocks)

        self.set_public_sharing(doc_id)

        # 把你本人加为协作者，文档出现在你的飞书“与我共享”并推送通知（手机端可直接打开）
        user_open_id = (os.environ.get("FEISHU_USER_OPEN_ID") or "").strip()
        if not user_open_id:
            print("  [飞书][严重] FEISHU_USER_OPEN_ID 未配置或为空 —— 文档不会进入你的飞书『与我共享』，"
                  "手机端必须先手动打开链接一次才能看到。"
                  "请在仓库 Settings > Secrets and variables > Actions 中配置该值（形如 ou_xxxx）。")
        else:
            self.add_collaborator(doc_id, user_open_id)

        link = f"https://bytedance.feishu.cn/docx/{doc_id}"
        # 兜底：主动发消息，确保手机端一定收到通知（不依赖『与我共享』列表的展示行为）
        if user_open_id:
            self.send_message(user_open_id, title, link, podcast_name)
        print(f"  [飞书] 文档链接: {link}")
        return link
