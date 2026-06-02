"""窗口缩放助手 - 无边框窗口边缘拖拽缩放"""

import tkinter as tk


class WindowResizer:
    """为无边框窗口添加边缘缩放功能"""

    EDGE = 6  # 边缘检测区域（像素）

    CURSOR_MAP = {
        "n":  "sb_v_double_arrow",
        "s":  "sb_v_double_arrow",
        "e":  "sb_h_double_arrow",
        "w":  "sb_h_double_arrow",
        "ne": "top_right_corner",
        "nw": "top_left_corner",
        "se": "bottom_right_corner",
        "sw": "bottom_left_corner",
    }

    def __init__(self, window, min_width=200, min_height=150):
        self.window = window
        self.min_width = min_width
        self.min_height = min_height
        self._resizing = False
        self._direction = ""
        self._start_x = 0
        self._start_y = 0
        self._start_w = 0
        self._start_h = 0
        self._start_win_x = 0
        self._start_win_y = 0

        self._bind_recursive()

    def _bind_recursive(self):
        """递归绑定到窗口和所有子控件"""
        def bind_all(widget):
            widget.bind("<Motion>", self._on_motion, add="+")
            widget.bind("<ButtonPress-1>", self._on_press, add="+")
            widget.bind("<B1-Motion>", self._on_drag, add="+")
            widget.bind("<ButtonRelease-1>", self._on_release, add="+")
            for child in widget.winfo_children():
                bind_all(child)

        # 延迟绑定，等子控件创建完毕
        self.window.after_idle(lambda: bind_all(self.window))

        # 也监听子控件新增
        original_update = self.window.update
        def patched_update(*args, **kwargs):
            original_update(*args, **kwargs)
            bind_all(self.window)
        # 不patch update，改用定时刷新
        self.window.after(100, lambda: bind_all(self.window))
        self.window.after(500, lambda: bind_all(self.window))

    def rebind(self):
        """重新绑定（窗口内容重建后调用）"""
        def bind_all(widget):
            widget.bind("<Motion>", self._on_motion, add="+")
            widget.bind("<ButtonPress-1>", self._on_press, add="+")
            widget.bind("<B1-Motion>", self._on_drag, add="+")
            widget.bind("<ButtonRelease-1>", self._on_release, add="+")
            for child in widget.winfo_children():
                bind_all(child)

        self.window.after_idle(lambda: bind_all(self.window))

    def _get_direction(self, event):
        """根据全局坐标检测边缘方向"""
        # 获取窗口在屏幕上的位置和大小
        wx = self.window.winfo_rootx()
        wy = self.window.winfo_rooty()
        ww = self.window.winfo_width()
        wh = self.window.winfo_height()

        # 鼠标屏幕坐标
        mx = event.x_root
        my = event.y_root

        e = self.EDGE

        # 检测各边缘
        left   = mx >= wx and mx < wx + e
        right  = mx <= wx + ww and mx > wx + ww - e
        top    = my >= wy and my < wy + e
        bottom = my <= wy + wh and my > wy + wh - e

        # 必须在窗口范围内
        in_x = wx <= mx <= wx + ww
        in_y = wy <= my <= wy + wh

        if not (in_x and in_y):
            return ""

        if top and left:     return "nw"
        if top and right:    return "ne"
        if bottom and left:  return "sw"
        if bottom and right: return "se"
        if top:    return "n"
        if bottom: return "s"
        if left:   return "w"
        if right:  return "e"
        return ""

    def _on_motion(self, event):
        if self._resizing:
            return

        direction = self._get_direction(event)
        if direction:
            try:
                self.window.config(cursor=self.CURSOR_MAP[direction])
            except Exception:
                pass
        else:
            try:
                self.window.config(cursor="")
            except Exception:
                pass

    def _on_press(self, event):
        direction = self._get_direction(event)
        if direction:
            self._direction = direction
            self._resizing = True
            self._start_x = event.x_root
            self._start_y = event.y_root
            self._start_w = self.window.winfo_width()
            self._start_h = self.window.winfo_height()
            self._start_win_x = self.window.winfo_x()
            self._start_win_y = self.window.winfo_y()

    def _on_drag(self, event):
        if not self._resizing:
            return

        dx = event.x_root - self._start_x
        dy = event.y_root - self._start_y

        new_w = self._start_w
        new_h = self._start_h
        new_x = self._start_win_x
        new_y = self._start_win_y

        d = self._direction

        if "e" in d:
            new_w = max(self.min_width, self._start_w + dx)
        if "w" in d:
            new_w = max(self.min_width, self._start_w - dx)
            if new_w > self.min_width:
                new_x = self._start_win_x + (self._start_w - new_w)
        if "s" in d:
            new_h = max(self.min_height, self._start_h + dy)
        if "n" in d:
            new_h = max(self.min_height, self._start_h - dy)
            if new_h > self.min_height:
                new_y = self._start_win_y + (self._start_h - new_h)

        self.window.geometry(f"{int(new_w)}x{int(new_h)}+{int(new_x)}+{int(new_y)}")

    def _on_release(self, event):
        if self._resizing:
            self._resizing = False
            self._direction = ""
            try:
                self.window.config(cursor="")
            except Exception:
                pass
