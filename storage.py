import os
import json
import datetime
from config import SAVE_DIR


def ensure_save_dir():
    """确保保存目录存在"""
    os.makedirs(SAVE_DIR, exist_ok=True)


def save_note(content, theme="yellow"):
    """保存便签，返回文件路径"""
    ensure_save_dir()
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    filename = f"note_{timestamp}.json"
    filepath = os.path.join(SAVE_DIR, filename)

    data = {
        "content": content,
        "theme": theme,
        "created": datetime.datetime.now().isoformat(),
    }

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    return filepath


def load_all_notes():
    """加载所有已保存的便签"""
    ensure_save_dir()
    notes = []
    for filename in sorted(os.listdir(SAVE_DIR), reverse=True):
        if filename.endswith(".json"):
            filepath = os.path.join(SAVE_DIR, filename)
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    data["filepath"] = filepath
                    notes.append(data)
            except Exception:
                pass
    return notes


def delete_note(filepath):
    """删除便签文件"""
    if os.path.exists(filepath):
        os.remove(filepath)
