"""Settings - read/write user config"""

import os
import json


# Save to user home directory (always writable, survives exe restarts)
_APP_DIR = os.path.join(os.path.expanduser("~"), ".floatnote")
os.makedirs(_APP_DIR, exist_ok=True)
SETTINGS_FILE = os.path.join(_APP_DIR, "settings.json")

DEFAULTS = {
    "hotkey": "ctrl+alt+n",
    "mode": "light",
    "auto_save": False,
    "save_dir": "",  # 空字符串表示首次运行
}


def load_settings():
    """加载设置，返回字典"""
    try:
        if os.path.exists(SETTINGS_FILE):
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                # 合并默认值
                result = DEFAULTS.copy()
                result.update(data)
                return result
    except Exception:
        pass
    return DEFAULTS.copy()


def save_settings(settings):
    """Save settings"""
    os.makedirs(_APP_DIR, exist_ok=True)
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(settings, f, ensure_ascii=False, indent=2)


def parse_hotkey(hotkey_str):
    """解析热键字符串为 Windows API 参数
    返回 (modifiers, vk_code) 或 None
    """
    parts = hotkey_str.lower().split("+")
    mods = 0
    vk = 0

    MOD_CONTROL = 0x0002
    MOD_ALT = 0x0001
    MOD_SHIFT = 0x0004
    MOD_WIN = 0x0008

    for part in parts:
        part = part.strip()
        if part == "ctrl":
            mods |= MOD_CONTROL
        elif part == "alt":
            mods |= MOD_ALT
        elif part == "shift":
            mods |= MOD_SHIFT
        elif part == "win":
            mods |= MOD_WIN
        elif len(part) == 1:
            # 单个字符键
            vk = ord(part.upper())
        else:
            # 功能键
            key_map = {
                "f1": 0x70, "f2": 0x71, "f3": 0x72, "f4": 0x73,
                "f5": 0x74, "f6": 0x75, "f7": 0x76, "f8": 0x77,
                "f9": 0x78, "f10": 0x79, "f11": 0x7A, "f12": 0x7B,
                "space": 0x20, "tab": 0x09, "enter": 0x0D,
                "esc": 0x1B, "delete": 0x2E, "insert": 0x2D,
                "home": 0x24, "end": 0x23, "pageup": 0x21, "pagedown": 0x22,
            }
            vk = key_map.get(part, 0)

    if vk == 0 or mods == 0:
        return None

    return (mods, vk)


def hotkey_display(hotkey_str):
    """把热键字符串转为显示格式"""
    return hotkey_str.upper().replace("+", " + ")
