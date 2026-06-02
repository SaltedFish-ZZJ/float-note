import os

APP_NAME = "浮笔 FloatNote"
VERSION = "0.7.0"

# 存储路径（首次运行时会弹窗让用户选择）
DEFAULT_SAVE_DIR = os.path.join(os.path.expanduser("~"), "Documents", "FloatNote")
SAVE_DIR = DEFAULT_SAVE_DIR

# 窗口默认设置
DEFAULT_WIDTH = 320
DEFAULT_HEIGHT = 400

# 热键设置
HOTKEY = "ctrl+alt+n"

# 主题系统
# 浅色模式
LIGHT = {
    "name": "light",
    "bg":        "#FFFFFF",
    "fg":        "#1D1D1F",
    "toolbar":   "#F5F5F7",
    "toolbar_fg": "#86868B",
    "border":    "#D2D2D7",
    "hover":     "#E8E8ED",
    "accent":    "#007AFF",      # 苹果蓝
    "danger":    "#FF3B30",      # 苹果红
    "pin_on":    "#FF9500",      # 苹果橙
    "pin_off":   "#C7C7CC",
    "save_flash":"#E8F5E9",
    "scrollbar": "#C7C7CC",
    "card_bg":   "#FFFFFF",
    "card_border":"#E5E5EA",
    "muted":     "#AEAEB2",
    "button_bg": "#F2F2F7",
    "button_fg": "#007AFF",
}

# 深色模式
DARK = {
    "name": "dark",
    "bg":        "#1C1C1E",
    "fg":        "#F5F5F7",
    "toolbar":   "#2C2C2E",
    "toolbar_fg": "#98989D",
    "border":    "#38383A",
    "hover":     "#3A3A3C",
    "accent":    "#0A84FF",
    "danger":    "#FF453A",
    "pin_on":    "#FF9F0A",
    "pin_off":   "#636366",
    "save_flash":"#1C3A1E",
    "scrollbar": "#636366",
    "card_bg":   "#2C2C2E",
    "card_border":"#38383A",
    "muted":     "#636366",
    "button_bg": "#2C2C2E",
    "button_fg": "#0A84FF",
}

DEFAULT_MODE = "light"  # 默认浅色模式

# 自动保存开关
AUTO_SAVE = False
