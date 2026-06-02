import tkinter as tk
from tkinter import messagebox
import ctypes
import ctypes.wintypes
import threading
import os
import sys
import pystray
from PIL import Image, ImageDraw

from config import APP_NAME, VERSION, DEFAULT_SAVE_DIR, LIGHT, DARK, DEFAULT_MODE, AUTO_SAVE
from sticky_note import StickyNote, set_window_rounded, set_window_dark_mode
from storage import load_all_notes, delete_note
from resizer import WindowResizer
from settings import load_settings, save_settings, parse_hotkey, hotkey_display

import config


WM_HOTKEY = 0x0312


def create_tray_icon():
    image = Image.new('RGBA', (64, 64), (255, 255, 255, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle([6, 6, 58, 58], radius=10, fill=(255, 213, 79, 255))
    draw.polygon([(42, 6), (58, 6), (58, 22)], fill=(240, 200, 60, 255))
    for y in [22, 30, 38, 46]:
        draw.line([(14, y), (50, y)], fill=(180, 150, 50, 200), width=2)
    return image


class FloatNoteApp:

    def __init__(self):
        self.notes = []
        self.hidden_notes = []
        self.tray_icon = None
        self.list_win = None
        self._list_geometry = None

        # 加载设置
        self.settings = load_settings()
        self.auto_save = self.settings.get("auto_save", False)
        self.current_mode = self.settings.get("mode", DEFAULT_MODE)
        self.hotkey_str = self.settings.get("hotkey", "ctrl+alt+n")
        self._hotkey_id = 1

        self.root = tk.Tk()
        self.root.title(APP_NAME)
        self.root.geometry("300x300+100+100")
        self.root.attributes("-topmost", True)
        self.root.overrideredirect(True)

        self.root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
        set_window_rounded(hwnd)
        set_window_dark_mode(hwnd, self.current_mode == "dark")

        self.root.attributes("-alpha", 0.97)

        self._drag_data = {"x": 0, "y": 0}
        self._build_control_panel()
        self._resizer = WindowResizer(self.root, min_width=240, min_height=220)
        self._start_hotkey_listener()
        self._setup_tray()

    def _get_style(self):
        return LIGHT if self.current_mode == "light" else DARK

    def _build_control_panel(self):
        s = self._get_style()
        self.root.configure(bg=s["border"])

        if hasattr(self, '_outer'):
            self._outer.destroy()
        self._outer = tk.Frame(
            self.root, bg=s["border"],
            highlightbackground=s["border"],
            highlightthickness=1, bd=0,
        )
        self._outer.pack(fill="both", expand=True)

        if hasattr(self, '_inner'):
            self._inner.destroy()
        self._inner = tk.Frame(self._outer, bg=s["bg"])
        self._inner.pack(fill="both", expand=True, padx=1, pady=1)

        # ===== 工具栏 =====
        toolbar = tk.Frame(self._inner, bg=s["toolbar"], height=38, cursor="fleur")
        toolbar.pack(fill="x")
        toolbar.pack_propagate(False)
        toolbar.bind("<Button-1>", self._start_drag)
        toolbar.bind("<B1-Motion>", self._on_drag)

        # 左侧 - 夜间模式
        mode_char = "☾" if self.current_mode == "light" else "☀"
        mode_btn = tk.Label(
            toolbar, text=mode_char, font=("Segoe UI Emoji", 14),
            bg=s["toolbar"], fg=s["toolbar_fg"], cursor="hand2",
        )
        mode_btn.pack(side="left", padx=(12, 0))
        mode_btn.bind("<Button-1>", lambda e: self._toggle_mode())

        # 左侧 - 标题
        tk.Label(
            toolbar, text="浮笔",
            font=("Microsoft YaHei UI", 10, "bold"),
            bg=s["toolbar"], fg=s["fg"], cursor="fleur",
        ).pack(side="left", padx=(10, 0))
        toolbar.winfo_children()[-1].bind("<Button-1>", self._start_drag)
        toolbar.winfo_children()[-1].bind("<B1-Motion>", self._on_drag)

        # 右侧按钮
        # 最小化
        min_btn = tk.Label(
            toolbar, text="─", font=("Microsoft YaHei UI", 14),
            bg=s["toolbar"], fg=s["toolbar_fg"], cursor="hand2", padx=6,
        )
        min_btn.pack(side="right", padx=(0, 4))
        min_btn.bind("<Button-1>", lambda e: self._hide_to_tray())
        min_btn.bind("<Enter>", lambda e: min_btn.config(fg=s["fg"]))
        min_btn.bind("<Leave>", lambda e: min_btn.config(fg=s["toolbar_fg"]))

        # 关闭
        close_btn = tk.Label(
            toolbar, text="✕", font=("Microsoft YaHei UI", 12),
            bg=s["toolbar"], fg=s["toolbar_fg"], cursor="hand2", padx=6,
        )
        close_btn.pack(side="right", padx=(0, 2))
        close_btn.bind("<Button-1>", lambda e: self._hide_to_tray())
        close_btn.bind("<Enter>", lambda e: close_btn.config(fg=s["danger"]))
        close_btn.bind("<Leave>", lambda e: close_btn.config(fg=s["toolbar_fg"]))

        # 分隔线
        tk.Frame(self._inner, height=1, bg=s["border"]).pack(fill="x")

        # ===== 内容区 =====
        # 标题
        title_frame = tk.Frame(self._inner, bg=s["bg"])
        title_frame.pack(fill="x", pady=(24, 0))

        tk.Label(
            title_frame, text="FloatNote",
            font=("Microsoft YaHei UI", 22, "bold"),
            bg=s["bg"], fg=s["fg"],
        ).pack()

        tk.Label(
            title_frame, text="随时记录，一闪而过的想法",
            font=("Microsoft YaHei UI", 9),
            bg=s["bg"], fg=s["muted"],
        ).pack(pady=(2, 0))

        # 新建按钮
        btn_frame = tk.Frame(self._inner, bg=s["bg"])
        btn_frame.pack(fill="x", padx=32, pady=(22, 10))

        new_btn = tk.Button(
            btn_frame, text="新建便签",
            font=("Microsoft YaHei UI", 11),
            bg=s["accent"], fg="#FFFFFF",
            activebackground=s["accent"],
            activeforeground="#FFFFFF",
            relief="flat", cursor="hand2",
            padx=50, pady=8, bd=0,
            command=self.create_note,
        )
        new_btn.pack()

        # 热键提示（可点击修改）
        hotkey_frame = tk.Frame(btn_frame, bg=s["bg"])
        hotkey_frame.pack(pady=(4, 0))

        display = hotkey_display(self.hotkey_str)
        hotkey_label = tk.Label(
            hotkey_frame, text=f"{display}",
            font=("Microsoft YaHei UI", 8),
            bg=s["bg"], fg=s["muted"], cursor="hand2",
        )
        hotkey_label.pack(side="left")
        hotkey_label.bind("<Button-1>", lambda e: self._change_hotkey())

        tk.Label(
            hotkey_frame, text="  [修改]",
            font=("Microsoft YaHei UI", 8),
            bg=s["bg"], fg=s["accent"], cursor="hand2",
        ).pack(side="left")
        hotkey_frame.winfo_children()[-1].bind("<Button-1>", lambda e: self._change_hotkey())

        # 自动保存
        self.auto_save_var = tk.BooleanVar(value=self.auto_save)
        tk.Checkbutton(
            self._inner, text="关闭时自动保存",
            font=("Microsoft YaHei UI", 10),
            variable=self.auto_save_var,
            command=lambda: (setattr(self, "auto_save", self.auto_save_var.get()), self.settings.update({"auto_save": self.auto_save_var.get()}), save_settings(self.settings)),
            bg=s["bg"], fg=s["fg"],
            selectcolor=s["bg"],
            activebackground=s["bg"], activeforeground=s["fg"],
        ).pack(pady=4)

        # 查看已保存
        tk.Button(
            self._inner, text="查看已保存",
            font=("Microsoft YaHei UI", 10),
            bg=s["button_bg"], fg=s["button_fg"],
            activebackground=s["hover"],
            relief="flat", cursor="hand2",
            padx=24, pady=4, bd=0,
            command=self._show_saved_notes,
        ).pack(pady=4)

        # 状态
        self.status_label = tk.Label(
            self._inner, text="就绪",
            font=("Microsoft YaHei UI", 8),
            bg=s["bg"], fg=s["muted"],
        )
        self.status_label.pack(side="bottom", pady=(0, 10))

    # ---- 拖动 ----

    def _start_drag(self, event):
        self._drag_data["x"] = event.x
        self._drag_data["y"] = event.y

    def _on_drag(self, event):
        x = self.root.winfo_x() + (event.x - self._drag_data["x"])
        y = self.root.winfo_y() + (event.y - self._drag_data["y"])
        self.root.geometry(f"+{x}+{y}")

    def _toggle_mode(self):
        self.current_mode = "dark" if self.current_mode == "light" else "light"
        self.settings["mode"] = self.current_mode
        save_settings(self.settings)
        self.root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
        set_window_dark_mode(hwnd, self.current_mode == "dark")
        self._build_control_panel()
        self._resizer.rebind()

        # 同步更新所有便签窗口
        for note in self.notes:
            note.mode = self.current_mode
            note.style = DARK if self.current_mode == "dark" else LIGHT
            note._apply_style()

        # 同步更新已保存列表
        self.refresh_saved_list()

    # ---- 托盘 ----

    def _setup_tray(self):
        def show(icon=None, item=None):
            self.root.after(0, self._show_from_tray)

        def quit(icon=None, item=None):
            self.root.after(0, self._quit_from_tray)

        menu = pystray.Menu(
            pystray.MenuItem("显示浮笔", show, default=True),
            pystray.MenuItem("新建便签", lambda i, item: self.root.after(0, self.create_note)),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("退出", quit),
        )
        self.tray_icon = pystray.Icon("FloatNote", create_tray_icon(), "浮笔", menu)
        threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def _hide_to_tray(self):
        self.root.withdraw()

    def _show_from_tray(self):
        self.root.deiconify()
        self.root.lift()
        self.root.attributes("-topmost", True)

        # 恢复被隐藏的便签
        while self.hidden_notes:
            note = self.hidden_notes.pop()
            try:
                note.window.deiconify()
                note.window.lift()
            except Exception:
                pass

    def _quit_from_tray(self):
        if self.tray_icon:
            self.tray_icon.stop()
        self.root.destroy()
        sys.exit(0)

    # ---- 热键 ----

    def _start_hotkey_listener(self):
        def listener():
            user32 = ctypes.windll.user32
            self._register_hotkey()

            msg = ctypes.wintypes.MSG()
            while True:
                if user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
                    if msg.message == WM_HOTKEY:
                        self.root.after(0, self.create_note)

        threading.Thread(target=listener, daemon=True).start()

    def _register_hotkey(self):
        """注册当前热键"""
        user32 = ctypes.windll.user32
        user32.UnregisterHotKey(None, self._hotkey_id)

        parsed = parse_hotkey(self.hotkey_str)
        if parsed:
            mods, vk = parsed
            success = user32.RegisterHotKey(None, self._hotkey_id, mods, vk)
            display = hotkey_display(self.hotkey_str)
            if success:
                self.root.after(0, lambda d=display: self.status_label.config(text=f"热键: {d}"))
            else:
                self.root.after(0, lambda: self.status_label.config(text="热键注册失败"))
        else:
            self.root.after(0, lambda: self.status_label.config(text="热键格式错误"))

    def _change_hotkey(self):
        """弹出对话框让用户按下新热键"""
        s = self._get_style()

        dialog = tk.Toplevel(self.root)
        dialog.title("")
        dialog.geometry("300x160")
        dialog.attributes("-topmost", True)
        dialog.overrideredirect(True)
        dialog.configure(bg=s["border"])

        inner = tk.Frame(dialog, bg=s["bg"])
        inner.pack(fill="both", expand=True, padx=1, pady=1)

        tk.Label(
            inner, text="请按下新的快捷键组合",
            font=("Microsoft YaHei UI", 12),
            bg=s["bg"], fg=s["fg"],
        ).pack(pady=(30, 10))

        hint = tk.Label(
            inner, text="例如: Ctrl+Alt+Q, Shift+F1",
            font=("Microsoft YaHei UI", 9),
            bg=s["bg"], fg=s["muted"],
        )
        hint.pack()

        result_label = tk.Label(
            inner, text="等待按键...",
            font=("Microsoft YaHei UI", 14, "bold"),
            bg=s["bg"], fg=s["accent"],
        )
        result_label.pack(pady=(10, 0))

        captured = {"mods": 0, "vk": 0, "keys": []}

        MOD_KEYS = {
            "Control_L": "ctrl", "Control_R": "ctrl",
            "Alt_L": "alt", "Alt_R": "alt",
            "Shift_L": "shift", "Shift_R": "shift",
            "Win_L": "win", "Win_R": "win",
        }

        def on_key_press(event):
            keysym = event.keysym

            if keysym in MOD_KEYS:
                mod_name = MOD_KEYS[keysym]
                if mod_name not in captured["keys"]:
                    captured["keys"].append(mod_name)
                return

            # 非修饰键
            key_name = keysym.lower()
            if len(key_name) > 1:
                # 功能键等
                captured["keys"].append(key_name)
            else:
                captured["keys"].append(key_name)

            # 构建热键字符串
            hotkey = "+".join(captured["keys"])
            result_label.config(text=hotkey.upper())

            # 延迟关闭对话框并保存
            def apply_hotkey():
                parsed = parse_hotkey(hotkey)
                if parsed:
                    self.hotkey_str = hotkey
                    self.settings["hotkey"] = hotkey
                    save_settings(self.settings)
                    self._register_hotkey()
                    dialog.destroy()
                else:
                    result_label.config(text="无效组合，需要 Ctrl/Alt/Shift+键")
                    captured["keys"] = []

            dialog.after(500, apply_hotkey)

        def on_escape(event):
            dialog.destroy()

        dialog.bind("<KeyPress>", on_key_press)
        dialog.bind("<Escape>", on_escape)
        dialog.focus_force()
        dialog.grab_set()

    # ---- 便签 ----

    def create_note(self, content="", mode=None):
        # 恢复被隐藏的便签
        while self.hidden_notes:
            note = self.hidden_notes.pop()
            try:
                note.window.deiconify()
                note.window.lift()
            except Exception:
                pass

        note = StickyNote(self, content, mode)
        self.notes.append(note)
        self._update_status()
        return note

    def remove_note(self, note):
        if note in self.notes:
            self.notes.remove(note)
        self._update_status()

    def _update_status(self):
        count = len(self.notes)
        self.status_label.config(text=f"{count} 个便签" if count else "就绪")

    # ---- 已保存列表 ----

    def refresh_saved_list(self):
        """刷新已保存列表（如果打开的话）"""
        if self.list_win:
            try:
                self._list_geometry = self.list_win.geometry()
            except Exception:
                pass
            self._safe_destroy_list()
            self._show_saved_notes()

    def _safe_destroy_list(self):
        """安全销毁列表窗口"""
        if self.list_win:
            try:
                self.list_win.destroy()
            except Exception:
                pass
            self.list_win = None

    def _show_saved_notes(self):
        notes = load_all_notes()
        if not notes:
            messagebox.showinfo("浮笔", "还没有保存过便签")
            return

        s = self._get_style()

        # 销毁旧窗口
        self._safe_destroy_list()

        list_win = tk.Toplevel(self.root)
        self.list_win = list_win
        list_win.protocol("WM_DELETE_WINDOW", self._close_list_win)
        list_win.title("")
        list_win.geometry(self._list_geometry if self._list_geometry else "420x540")
        self._list_geometry = None
        list_win.overrideredirect(True)
        list_win.configure(bg=s["border"])

        list_win.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(list_win.winfo_id())
        set_window_rounded(hwnd)
        set_window_dark_mode(hwnd, self.current_mode == "dark")

        inner = tk.Frame(list_win, bg=s["bg"])
        inner.pack(fill="both", expand=True, padx=1, pady=1)

        # ===== 工具栏 =====
        toolbar = tk.Frame(inner, bg=s["toolbar"], height=38, cursor="fleur")
        toolbar.pack(fill="x")
        toolbar.pack_propagate(False)

        # 拖动
        list_drag = {"x": 0, "y": 0}
        def list_start_drag(e):
            list_drag["x"] = e.x
            list_drag["y"] = e.y
        def list_on_drag(e):
            x = list_win.winfo_x() + (e.x - list_drag["x"])
            y = list_win.winfo_y() + (e.y - list_drag["y"])
            list_win.geometry(f"+{x}+{y}")
        toolbar.bind("<Button-1>", list_start_drag)
        toolbar.bind("<B1-Motion>", list_on_drag)

        # 置顶按钮
        if not hasattr(self, '_list_pinned'):
            self._list_pinned = True
        list_win.attributes("-topmost", self._list_pinned)
        list_pin = tk.Label(
            toolbar, text="📌", font=("Segoe UI Emoji", 11),
            bg=s["toolbar"], fg=s["pin_on"] if self._list_pinned else s["pin_off"],
            cursor="hand2", padx=4,
        )
        list_pin.pack(side="left", padx=(10, 0))
        def toggle_list_pin(e=None):
            self._list_pinned = not self._list_pinned
            list_win.attributes("-topmost", self._list_pinned)
            list_pin.config(fg=s["pin_on"] if self._list_pinned else s["pin_off"])
        list_pin.bind("<Button-1>", toggle_list_pin)

        # 夜间模式
        list_mode_char = "☾" if self.current_mode == "light" else "☀"
        list_mode_btn = tk.Label(
            toolbar, text=list_mode_char, font=("Segoe UI Emoji", 13),
            bg=s["toolbar"], fg=s["toolbar_fg"], cursor="hand2", padx=4,
        )
        list_mode_btn.pack(side="left", padx=(8, 0))
        list_mode_btn.bind("<Button-1>", lambda e: self._toggle_mode())

        # 计数
        tk.Label(
            toolbar, text=f"{len(notes)} 条便签",
            font=("Microsoft YaHei UI", 10),
            bg=s["toolbar"], fg=s["toolbar_fg"], cursor="fleur",
        ).pack(side="left", padx=(10, 0))
        toolbar.winfo_children()[-1].bind("<Button-1>", list_start_drag)
        toolbar.winfo_children()[-1].bind("<B1-Motion>", list_on_drag)

        # 关闭
        list_close = tk.Label(
            toolbar, text="✕", font=("Microsoft YaHei UI", 12),
            bg=s["toolbar"], fg=s["toolbar_fg"], cursor="hand2", padx=6,
        )
        list_close.pack(side="right", padx=(0, 8))
        list_close.bind("<Button-1>", lambda e: self._close_list_win())
        list_close.bind("<Enter>", lambda e: list_close.config(fg=s["danger"]))
        list_close.bind("<Leave>", lambda e: list_close.config(fg=s["toolbar_fg"]))

        # 分隔线
        tk.Frame(inner, height=1, bg=s["border"]).pack(fill="x")

        # ===== 搜索框 =====
        search_frame = tk.Frame(inner, bg=s["bg"])
        search_frame.pack(fill="x", padx=12, pady=(10, 6))

        search_var = tk.StringVar()
        search_entry = tk.Entry(
            search_frame, textvariable=search_var,
            font=("Microsoft YaHei UI", 10),
            bg=s["card_bg"], fg=s["fg"],
            insertbackground=s["fg"],
            relief="flat", bd=0,
            highlightthickness=1,
            highlightbackground=s["card_border"],
            highlightcolor=s["accent"],
        )
        search_entry.pack(fill="x", ipady=6, ipadx=8)

        # ===== 列表区域 =====
        canvas_frame = tk.Frame(inner, bg=s["bg"])
        canvas_frame.pack(fill="both", expand=True)

        canvas = tk.Canvas(canvas_frame, bg=s["bg"], highlightthickness=0)
        scrollbar = tk.Scrollbar(
            canvas_frame, orient="vertical", command=canvas.yview,
            bg=s["bg"], troughcolor=s["bg"],
            activebackground=s["scrollbar"], width=5,
        )
        scroll_frame = tk.Frame(canvas, bg=s["bg"])
        scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        # 渲染列表项
        def render_list(note_list):
            for w in scroll_frame.winfo_children():
                w.destroy()
            for note_data in note_list:
                self._create_note_item(scroll_frame, note_data, list_win, s)
            canvas.configure(scrollregion=canvas.bbox("all"))

        render_list(notes)

        # 搜索过滤
        def on_search(*args):
            keyword = search_var.get().strip().lower()
            if not keyword:
                render_list(notes)
            else:
                filtered = [n for n in notes if keyword in n.get("content", "").lower()]
                render_list(filtered)

        search_var.trace_add("write", on_search)

        scrollbar.pack(side="right", fill="y", padx=(0, 1))
        canvas.pack(side="left", fill="both", expand=True)

        # 鼠标滚轮 - 只绑定到列表窗口
        def on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        canvas.bind("<MouseWheel>", on_mousewheel)
        scroll_frame.bind("<MouseWheel>", on_mousewheel)
        list_win.bind("<MouseWheel>", on_mousewheel)
        canvas_frame.bind("<MouseWheel>", on_mousewheel)
        inner.bind("<MouseWheel>", on_mousewheel)

        # 启用边缘缩放
        WindowResizer(list_win, min_width=300, min_height=300)

    def _create_note_item(self, parent, note_data, list_win, s):
        item = tk.Frame(
            parent, bg=s["card_bg"],
            highlightbackground=s["card_border"],
            highlightthickness=1, bd=0,
        )
        item.pack(fill="x", padx=12, pady=4)

        content = note_data.get("content", "")[:60]
        created = note_data.get("created", "")[:16].replace("T", " ")

        tk.Label(
            item, text=content,
            font=("Microsoft YaHei UI", 10),
            bg=s["card_bg"], fg=s["fg"],
            anchor="w", justify="left", wraplength=340,
        ).pack(fill="x", padx=10, pady=(8, 0))

        bottom = tk.Frame(item, bg=s["card_bg"])
        bottom.pack(fill="x", padx=10, pady=(2, 8))

        tk.Label(
            bottom, text=created,
            font=("Microsoft YaHei UI", 8),
            bg=s["card_bg"], fg=s["muted"],
        ).pack(side="left")

        filepath = note_data.get("filepath", "")
        full_content = note_data.get("content", "")

        tk.Button(
            bottom, text="删除",
            font=("Microsoft YaHei UI", 9),
            bg=s["card_bg"], fg=s["danger"],
            relief="flat", cursor="hand2", bd=0,
            command=lambda: self._delete_from_list(filepath),
        ).pack(side="right")

        tk.Button(
            bottom, text="复制",
            font=("Microsoft YaHei UI", 9),
            bg=s["card_bg"], fg=s["muted"],
            relief="flat", cursor="hand2", bd=0,
            command=lambda c=full_content: self._copy_to_clipboard(c),
        ).pack(side="right", padx=(0, 10))

        tk.Button(
            bottom, text="打开",
            font=("Microsoft YaHei UI", 9),
            bg=s["card_bg"], fg=s["accent"],
            relief="flat", cursor="hand2", bd=0,
            command=lambda: self._open_from_list(note_data),
        ).pack(side="right", padx=(0, 10))

    def _copy_to_clipboard(self, content):
        self.root.clipboard_clear()
        self.root.clipboard_append(content)
        self.status_label.config(text="已复制到剪贴板")
        self.root.after(1500, lambda: self.status_label.config(text="就绪"))

    def _open_from_list(self, note_data):
        self.create_note(
            content=note_data.get("content", ""),
            mode=self.current_mode,
        )

    def _delete_from_list(self, filepath):
        if messagebox.askyesno("浮笔", "确定删除这条便签吗？"):
            delete_note(filepath)
            self.refresh_saved_list()

    def _close_list_win(self):
        if self.list_win:
            try:
                self.list_win.destroy()
            except Exception:
                pass
            self.list_win = None

    # ---- 主循环 ----

    def run(self):
        self.root.mainloop()
        try:
            ctypes.windll.user32.UnregisterHotKey(None, 1)
        except Exception:
            pass


def main():
    # 防止多开
    mutex = ctypes.windll.kernel32.CreateMutexW(None, True, "FloatNote_SingleInstance")
    if ctypes.windll.kernel32.GetLastError() == 183:
        try:
            root = tk.Tk()
            root.withdraw()
            messagebox.showinfo("浮笔", "浮笔已在运行中\n请查看右下角托盘图标")
            root.destroy()
        except Exception:
            pass
        return

    # 加载设置
    settings = load_settings()

    # 首次运行：选择存储路径
    save_dir = settings.get("save_dir", "")
    if not save_dir:
        root = tk.Tk()
        root.withdraw()

        messagebox.showinfo(
            "浮笔 FloatNote",
            "欢迎使用浮笔！\n\n请选择便签保存位置\n（默认保存在文档文件夹）"
        )

        from tkinter import filedialog
        save_dir = filedialog.askdirectory(
            title="选择便签保存文件夹",
            initialdir=os.path.join(os.path.expanduser("~"), "Documents"),
        )

        if not save_dir:
            save_dir = DEFAULT_SAVE_DIR

        save_dir = os.path.join(save_dir, "FloatNote")
        settings["save_dir"] = save_dir
        save_settings(settings)
        root.destroy()

    # 设置全局存储路径
    config.SAVE_DIR = save_dir

    os.makedirs(save_dir, exist_ok=True)
    app = FloatNoteApp()
    print(f"浮笔 FloatNote v{VERSION} 已启动")
    print(f"按 {hotkey_display(app.hotkey_str)} 呼出新便签")
    print(f"保存在: {save_dir}")
    app.run()


if __name__ == "__main__":
    main()
