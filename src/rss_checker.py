"""
RSS 播客订阅检查器
使用 xml.etree + requests 解析 RSS，避免 feedparser 兼容性问题
"""
import hashlib
import json
import os
import re
import requests
import xml.etree.ElementTree as ET


STATE_FILE = "state.json"


def load_state() -> dict:
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"processed": []}


def save_state(state: dict):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def episode_id(entry: dict) -> str:
    for key in ["guid", "link", "title"]:
        val = entry.get(key, "")
        if val:
            return hashlib.md5(val.encode()).hexdigest()
    return None


def parse_rss(xml_text: str) -> list:
    """用 xml.etree 解析 RSS XML，返回条目列表"""
    # RSS 可能包含 HTML entities，需要先清理
    xml_clean = re.sub(r'&(?!amp;|lt;|gt;|quot;|apos;)', '&amp;', xml_text)
    root = ET.fromstring(xml_clean)
    items = []

    for item in root.iter("item"):
        entry = {
            "title": _text(item, "title"),
            "link": _text(item, "link"),
            "guid": _text(item, "guid"),
            "summary": _text(item, "description"),
            "published": _text(item, "pubDate"),
            "duration": _text(item, "duration", ns={"itunes": "http://www.itunes.com/dtds/podcast-1.0.dtd"}, xpath="itunes:duration"),
        }

        # 音频 enclosure
        enc = item.find("enclosure")
        if enc is not None:
            entry["audio_url"] = enc.get("url", "")

        # content:encoded (更多文字内容)
        for el in item:
            if el.tag.endswith("encoded") and "content" in el.tag:
                text = (el.text or "").strip()
                if text and len(text) > len(entry.get("summary", "")):
                    entry["summary"] = text

        items.append(entry)

    return items


def _text(parent, tag, ns=None, xpath=None):
    if xpath:
        el = parent.find(xpath, ns)
    else:
        el = parent.find(tag)
    return (el.text or "").strip() if el is not None and el.text else ""


def check_podcast(rss_url: str, podcast_name: str, state: dict) -> list:
    """检查单个播客的 RSS，返回新节目列表"""
    print(f"  [RSS] 下载 {rss_url}")
    resp = requests.get(rss_url, timeout=30)
    resp.raise_for_status()

    entries = parse_rss(resp.text)
    print(f"  [RSS] 解析到 {len(entries)} 个条目")

    processed = set(state.get("processed", []))
    new_episodes = []

    for entry in entries:
        eid = episode_id(entry)
        if eid is None or eid in processed:
            continue

        episode = {
            "id": eid,
            "podcast": podcast_name,
            "title": entry.get("title", "无标题"),
            "summary": entry.get("summary", ""),
            "audio_url": entry.get("audio_url", None),
            "published": entry.get("published", ""),
            "link": entry.get("link", ""),
        }
        new_episodes.append((eid, episode))

    return new_episodes


def check_all(config: dict, source_errors: list = None) -> list:
    """检查全部播客，主 RSS 失败时依次尝试备用 RSS。

    只负责发现新节目，不写入 state。标记“已处理”必须在 main 中、
    单集成功写入飞书之后才进行，否则处理失败的节目会被误标为已完成。
    source_errors 由调用方传入时，会收集主备源均失败的节目，便于主程序
    在处理完其他可用源后以失败状态退出，避免 Actions 出现假成功。
    """
    state = load_state()
    all_new = []

    for podcast in config.get("podcasts", []):
        name = podcast.get("name", "未知播客")
        rss_urls = []
        for url in [podcast.get("rss_url", "")] + podcast.get("fallback_rss_urls", []):
            if url and url not in rss_urls:
                rss_urls.append(url)
        if not rss_urls:
            print(f"[跳过] {name}: 无 RSS 地址")
            continue

        print(f"[检查] {name}")
        errors = []
        for index, rss_url in enumerate(rss_urls):
            source_type = "主源" if index == 0 else f"备用源 {index}"
            try:
                new = check_podcast(rss_url, name, state)
                print(f"  [{source_type}可用] {rss_url}")
                all_new.extend(new)
                for eid, ep in new:
                    print(f"  [新] {ep['title'][:50]}")
                break
            except Exception as e:
                error = f"{source_type}失败: {e}"
                errors.append(error)
                print(f"  [错误] {name}: {error}")
        else:
            message = f"{name}: 主备 RSS 均不可用（{'；'.join(errors)}）"
            print(f"  [严重] {message}")
            if source_errors is not None:
                source_errors.append(message)

    print(f"[完成] 共发现 {len(all_new)} 个新节目")
    return all_new


def mark_processed(eid: str):
    """单集成功写入飞书后，才将其标记为已处理（每成功一集即落盘）。"""
    state = load_state()
    processed = state.setdefault("processed", [])
    if eid not in processed:
        processed.append(eid)
        save_state(state)
        print(f"  [状态] 已标记完成: {eid[:12]}")
