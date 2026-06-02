import tkinter as tk
from tkinter import messagebox
import ctypes
import ctypes.wintypes
import datetime
import math
from config import LIGHT, DARK, DEFAULT_MODE, DEFAULT_WIDTH, DEFAULT_HEIGHT
from storage import save_note
from resizer import WindowResizer


# Windows 圆角 API
DWMWA_USE_IMMERSIVE_DARK_MODE = 20
DWMWA_WINDOW_CORNER_PREFERENCE = 33
DWMWCP_ROUND = 2
DWMWCP_ROUNDSMALL = 3


def set_window_rounded(hwnd, radius=12):
    """设置窗口圆角 (Windows 11)"""
    try:
        dwmapi = ctypes.windll.dwmapi
        # 尝试 Win11 原生圆角
        value = ctypes.c_int(DWMWCP_ROUND)
        dwmapi.DwmSetWindowAttribute(
            hwnd, DWMWA_WINDOW_CORNER_PREFERENCE,
            ctypes.byref(value), ctypes.sizeof(value)
        )
    except Exception:
        pass


def set_window_dark_mode(hwnd, dark=True):
    """设置窗口暗色模式"""
    try:
        dwmapi = ctypes.windll.dwmapi
        value = ctypes.c_int(1 if dark else 0)
        dwmapi.DwmSetWindowAttribute(
            hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE,
            ctypes.byref(value), ctypes.sizeof(value)
        )
    except Exception:
        pass


def create_rounded_rect(canvas, x1, y1, x2, y2, radius=10, **kwargs):
    """在 Canvas 上绘制圆角矩形"""
    points = [
        x1 + radius, y1,
        x2 - radius, y1,
        x2, y1, x2, y1 + radius,
        x2, y2 - radius,
        x2, y2, x2 - radius, y2,
        x1 + radius, y2,
        x1, y2, x1, y2 - radius,
        x1, y1 + radius,
        x1, y1, x1 + radius, y1,
    ]
    return canvas.create_polygon(points, smooth=True, **kwargs)


class BtnIcon:
    """Windows 风格按钮图标绘制"""
    CLOSE = "✕"
    MINIMIZE = "─"
    PIN_ON = "📌"
    PIN_OFF = "○"


class StickyNote:

    _counter = 0

    def __init__(self, parent_app, content="", mode=None):
        self.parent_app = parent_app
        self.mode = mode or parent_app.current_mode
        self.saved = False
        self.filepath = None
        self.pinned = True
        self.last_saved_content = content
        self.style = LIGHT if self.mode == "light" else DARK

        StickyNote._counter += 1
        self.note_id = StickyNote._counter

        self.window = tk.Toplevel()
        self.window.title("")
        self.window.geometry(f"{DEFAULT_WIDTH}x{DEFAULT_HEIGHT}")
        self.window.attributes("-topmost", True)
        self.window.overrideredirect(True)
        self.window.configure(bg=self.style["border"])

        offset_x = 80 + (self.note_id % 6) * 35
        offset_y = 80 + (self.note_id % 6) * 35
        self.window.geometry(f"+{offset_x}+{offset_y}")

        self.window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(self.window.winfo_id())
        set_window_rounded(hwnd)
        set_window_dark_mode(hwnd, self.mode == "dark")

        self.window.attributes("-alpha", 0.97)

        self._drag_data = {"x": 0, "y": 0}
        self.font_size = 12
        self._build_ui(content)
        self._bind_events()

        # 启用边缘缩放
        WindowResizer(self.window, min_width=220, min_height=180)

    def _build_ui(self, content):
        s = self.style

        # 外边框 (1px 圆角感)
        self.outer = tk.Frame(
            self.window, bg=s["border"],
            highlightbackground=s["border"],
            highlightthickness=1, bd=0,
        )
        self.outer.pack(fill="both", expand=True)

        # 内容容器
        self.inner = tk.Frame(self.outer, bg=s["bg"])
        self.inner.pack(fill="both", expand=True, padx=1, pady=1)

        # ===== 顶部工具栏 =====
        self.toolbar = tk.Frame(self.inner, bg=s["toolbar"], height=40, cursor="fleur")
        self.toolbar.pack(fill="x", side="top")
        self.toolbar.pack_propagate(False)

        self.toolbar.bind("<Button-1>", self._start_drag)
        self.toolbar.bind("<B1-Motion>", self._on_drag)

        # 左侧 - 置顶按钮
        self.pin_btn = tk.Label(
            self.toolbar, text="📌", font=("Segoe UI Emoji", 11),
            bg=s["toolbar"],
            fg=s["pin_on"] if self.pinned else s["pin_off"],
            cursor="hand2", padx=4,
        )
        self.pin_btn.pack(side="left", padx=(12, 0))
        self.pin_btn.bind("<Button-1>", lambda e: self._toggle_pin())

        # 左侧 - 夜间模式
        mode_char = "☾" if self.mode == "light" else "☀"
        self.mode_btn = tk.Label(
            self.toolbar, text=mode_char, font=("Segoe UI Emoji", 13),
            bg=s["toolbar"], fg=s["toolbar_fg"], cursor="hand2", padx=4,
        )
        self.mode_btn.pack(side="left", padx=(8, 0))
        self.mode_btn.bind("<Button-1>", lambda e: self._toggle_mode())

        # 左侧 - 时间
        now = datetime.datetime.now().strftime("%m/%d %H:%M")
        self.time_label = tk.Label(
            self.toolbar, text=now,
            font=("Microsoft YaHei UI", 9),
            bg=s["toolbar"], fg=s["muted"], cursor="fleur",
        )
        self.time_label.pack(side="left", padx=(10, 0))
        self.time_label.bind("<Button-1>", self._start_drag)
        self.time_label.bind("<B1-Motion>", self._on_drag)

        # 左侧 - 字号显示
        self.size_label = tk.Label(
            self.toolbar, text=f"{self.font_size}px",
            font=("Microsoft YaHei UI", 8),
            bg=s["toolbar"], fg=s["muted"],
        )
        self.size_label.pack(side="left", padx=(8, 0))

        # 右侧按钮
        # 最小化
        self.min_btn = tk.Label(
            self.toolbar, text="─", font=("Microsoft YaHei UI", 14),
            bg=s["toolbar"], fg=s["toolbar_fg"], cursor="hand2", padx=6,
        )
        self.min_btn.pack(side="right", padx=(0, 4))
        self.min_btn.bind("<Button-1>", lambda e: self._minimize())
        self.min_btn.bind("<Enter>", lambda e: self.min_btn.config(fg=s["fg"]))
        self.min_btn.bind("<Leave>", lambda e: self.min_btn.config(fg=s["toolbar_fg"]))

        # 关闭
        self.close_btn = tk.Label(
            self.toolbar, text="✕", font=("Microsoft YaHei UI", 12),
            bg=s["toolbar"], fg=s["toolbar_fg"], cursor="hand2", padx=6,
        )
        self.close_btn.pack(side="right", padx=(0, 2))
        self.close_btn.bind("<Button-1>", lambda e: self._on_close())
        self.close_btn.bind("<Enter>", lambda e: self.close_btn.config(fg=s["danger"]))
        self.close_btn.bind("<Leave>", lambda e: self.close_btn.config(fg=s["toolbar_fg"]))

        # 分隔线
        self.sep = tk.Frame(self.inner, height=1, bg=s["border"])
        self.sep.pack(fill="x")

        # ===== 文本编辑区 =====
        text_frame = tk.Frame(self.inner, bg=s["bg"])
        text_frame.pack(fill="both", expand=True)

        self.text_area = tk.Text(
            text_frame,
            font=("Microsoft YaHei UI", 12),
            bg=s["bg"], fg=s["fg"],
            insertbackground=s["fg"],
            relief="flat", wrap="word",
            padx=16, pady=12,
            selectbackground=s["accent"],
            selectforeground="#FFFFFF",
            undo=True, spacing1=2, spacing3=2,
            bd=0, highlightthickness=0,
        )

        self.scrollbar = tk.Scrollbar(
            text_frame, command=self.text_area.yview,
            bg=s["bg"], troughcolor=s["bg"],
            activebackground=s["scrollbar"],
            width=5, bd=0, highlightthickness=0,
        )
        self.text_area.configure(yscrollcommand=self.scrollbar.set)

        self.scrollbar.pack(side="right", fill="y", padx=(0, 1))
        self.text_area.pack(side="left", fill="both", expand=True)

        if content:
            self.text_area.insert("1.0", content)

        self.text_area.focus_set()

    def _bind_events(self):
        self.window.protocol("WM_DELETE_WINDOW", self._on_close)
        self.window.bind("<Control-s>", lambda e: self._save())
        self.window.bind("<Control-n>", lambda e: self.parent_app.create_note())
        self.window.bind("<Control-Shift-c>", lambda e: self._copy_all())

        # Ctrl+滚轮调整字体大小
        self.text_area.bind("<Control-MouseWheel>", self._adjust_font_size)

    def _copy_all(self):
        """复制全部内容到剪贴板"""
        content = self.text_area.get("1.0", "end-1c").strip()
        if content:
            self.window.clipboard_clear()
            self.window.clipboard_append(content)
            s = self.style
            original_fg = self.time_label.cget("fg")
            self.time_label.config(text="已复制", fg=s["accent"])
            self.window.after(1000, lambda: (
                self.time_label.config(text=datetime.datetime.now().strftime("%m/%d %H:%M"), fg=original_fg)
            ))

    def _adjust_font_size(self, event):
        """Ctrl+滚轮调整字号"""
        if event.delta > 0:
            self.font_size = min(36, self.font_size + 1)
        else:
            self.font_size = max(8, self.font_size - 1)

        self.text_area.configure(font=("Microsoft YaHei UI", self.font_size))
        self.size_label.configure(text=f"{self.font_size}px")

    def _start_drag(self, event):
        self._drag_data["x"] = event.x
        self._drag_data["y"] = event.y

    def _on_drag(self, event):
        x = self.window.winfo_x() + (event.x - self._drag_data["x"])
        y = self.window.winfo_y() + (event.y - self._drag_data["y"])
        self.window.geometry(f"+{x}+{y}")

    def _is_content_changed(self):
        current = self.text_area.get("1.0", "end-1c").strip()
        return current != self.last_saved_content

    def _toggle_pin(self):
        self.pinned = not self.pinned
        self.window.attributes("-topmost", self.pinned)
        s = self.style
        self.pin_btn.config(fg=s["pin_on"] if self.pinned else s["pin_off"])

    def _minimize(self):
        """最小化 = 隐藏窗口"""
        self.window.withdraw()
        self.parent_app.hidden_notes.append(self)

    def _toggle_mode(self):
        """切换模式 - 委托给主应用统一处理"""
        self.parent_app._toggle_mode()

        # 更新窗口暗色模式属性
        self.window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(self.window.winfo_id())
        set_window_dark_mode(hwnd, self.mode == "dark")

    def _apply_style(self):
        s = self.style

        def set_bg(widget, bg_key="bg"):
            try:
                widget.configure(bg=s[bg_key])
            except Exception:
                pass

        def set_fg(widget, fg_key="fg"):
            try:
                widget.configure(fg=s[fg_key])
            except Exception:
                pass

        set_bg(self.outer, "border")
        set_bg(self.inner)
        set_bg(self.toolbar, "toolbar")
        set_bg(self.time_label, "toolbar")
        set_fg(self.time_label, "muted")
        set_bg(self.size_label, "toolbar")
        set_fg(self.size_label, "muted")
        set_bg(self.mode_btn, "toolbar")
        set_fg(self.mode_btn, "toolbar_fg")
        set_bg(self.close_btn, "toolbar")
        set_fg(self.close_btn, "toolbar_fg")
        set_bg(self.min_btn, "toolbar")
        set_fg(self.min_btn, "toolbar_fg")
        set_bg(self.pin_btn, "toolbar")
        self.pin_btn.configure(fg=s["pin_on"] if self.pinned else s["pin_off"])
        set_bg(self.sep, "border")

        mode_char = "☾" if self.mode == "light" else "☀"
        self.mode_btn.configure(text=mode_char)

        self.text_area.configure(
            bg=s["bg"], fg=s["fg"],
            insertbackground=s["fg"],
            selectbackground=s["accent"],
        )
        self.scrollbar.configure(bg=s["bg"], troughcolor=s["bg"])

    def _save(self):
        content = self.text_area.get("1.0", "end-1c").strip()
        if content:
            self.filepath = save_note(content, self.mode)
            self.saved = True
            self.last_saved_content = content

            # 保存闪烁
            original_bg = self.text_area.cget("bg")
            self.text_area.configure(bg=self.style["save_flash"])
            self.window.after(
                300, lambda: self.text_area.configure(bg=original_bg)
            )

            # 刷新已保存列表
            self.parent_app.refresh_saved_list()
    def _on_close(self):
        content = self.text_area.get("1.0", "end-1c").strip()

        if not content:
            self._destroy()
            return

        if not self._is_content_changed():
            self._destroy()
            return

        if self.parent_app.auto_save:
            self._save()
            self._destroy()
            return

        result = messagebox.askyesnocancel(
            "浮笔",
            "要保存这个便签吗？\n\n"
            "是 = 保存并关闭\n"
            "否 = 直接关闭（不保存）\n"
            "取消 = 继续编辑",
            parent=self.window,
        )

        if result is True:
            self._save()
            self._destroy()
        elif result is False:
            self._destroy()

    def _destroy(self):
        self.parent_app.remove_note(self)
        self.window.destroy()
