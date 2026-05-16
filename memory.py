import json
import os
from datetime import datetime
from config import CHAT_HISTORY_FILE, MEMOS_FILE, MAX_HISTORY_TURNS


def load_history(chat_id: int) -> list:
    if not os.path.exists(CHAT_HISTORY_FILE):
        return []
    with open(CHAT_HISTORY_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get(str(chat_id), [])


def save_history(chat_id: int, history: list) -> None:
    data = {}
    if os.path.exists(CHAT_HISTORY_FILE):
        with open(CHAT_HISTORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    data[str(chat_id)] = history[-(MAX_HISTORY_TURNS * 2):]
    with open(CHAT_HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def clear_history(chat_id: int) -> None:
    save_history(chat_id, [])


def add_memo(content: str) -> int:
    memos = []
    if os.path.exists(MEMOS_FILE):
        with open(MEMOS_FILE, "r", encoding="utf-8") as f:
            memos = json.load(f)
    entry = {
        "id": len(memos) + 1,
        "content": content,
        "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    memos.append(entry)
    with open(MEMOS_FILE, "w", encoding="utf-8") as f:
        json.dump(memos, f, ensure_ascii=False, indent=2)
    return entry["id"]


def get_memos() -> list:
    if not os.path.exists(MEMOS_FILE):
        return []
    with open(MEMOS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)
