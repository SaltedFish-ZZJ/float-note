"""FloatNote - Full Installer with Embedded Python"""

import tkinter as tk
from tkinter import filedialog, messagebox
import subprocess
import sys
import os
import json
import urllib.request
import zipfile
import shutil
import threading


APP_NAME = "FloatNote"
VERSION = "0.8.1"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PYTHON_DIR = os.path.join(SCRIPT_DIR, "python")
DEFAULT_SAVE_DIR = os.path.join(os.path.expanduser("~"), "Documents", "FloatNote")

# Python 3.10 embeddable (64-bit, most compatible with PyInstaller ecosystem)
PYTHON_EMBED_URL = "https://www.python.org/ftp/python/3.10.11/python-3.10.11-embed-amd64.zip"
GET_PIP_URL = "https://bootstrap.pypa.io/get-pip.py"


class Installer:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("FloatNote Installer")
        self.root.geometry("460x380")
        self.root.resizable(False, False)
        self.root.configure(bg="#FFFFFF")

        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - 460) // 2
        y = (sh - 380) // 2
        self.root.geometry(f"+{x}+{y}")

        self.save_dir = DEFAULT_SAVE_DIR
        self.installing = False

        self._build_ui()

    def _build_ui(self):
        tk.Label(
            self.root, text="FloatNote",
            font=("Arial", 24, "bold"),
            bg="#FFFFFF", fg="#1D1D1F",
        ).pack(pady=(30, 0))

        tk.Label(
            self.root, text="Sticky notes, one hotkey away",
            font=("Arial", 9),
            bg="#FFFFFF", fg="#86868B",
        ).pack()

        tk.Label(
            self.root, text=f"v{VERSION}",
            font=("Arial", 8),
            bg="#FFFFFF", fg="#AEAEB2",
        ).pack(pady=(0, 15))

        # Save location
        path_frame = tk.Frame(self.root, bg="#FFFFFF")
        path_frame.pack(fill="x", padx=40, pady=5)

        tk.Label(
            path_frame, text="Save notes to:",
            font=("Arial", 10),
            bg="#FFFFFF", fg="#333333",
        ).pack(anchor="w")

        entry_frame = tk.Frame(path_frame, bg="#FFFFFF")
        entry_frame.pack(fill="x", pady=(4, 0))

        self.path_entry = tk.Entry(
            entry_frame,
            font=("Arial", 10),
            bg="#F5F5F7", fg="#1D1D1F",
            relief="flat", bd=0,
            highlightthickness=1,
            highlightbackground="#D2D2D7",
            highlightcolor="#007AFF",
        )
        self.path_entry.pack(side="left", fill="x", expand=True, ipady=6, ipadx=8)
        self.path_entry.insert(0, self.save_dir)

        tk.Button(
            entry_frame, text="Browse",
            font=("Arial", 9),
            bg="#F2F2F7", fg="#007AFF",
            relief="flat", cursor="hand2",
            padx=12, pady=4,
            command=self._browse,
        ).pack(side="right", padx=(8, 0))

        # Progress
        self.progress_frame = tk.Frame(self.root, bg="#FFFFFF")
        self.progress_frame.pack(fill="x", padx=40, pady=(20, 5))

        self.progress_bg = tk.Frame(self.progress_frame, bg="#E5E5EA", height=6)
        self.progress_bg.pack(fill="x")
        self.progress_bg.pack_propagate(False)

        self.progress_bar = tk.Frame(self.progress_bg, bg="#007AFF", height=6)
        self.progress_bar.place(x=0, y=0, relheight=1, width=0)

        self.status_label = tk.Label(
            self.root, text="Click Install to begin",
            font=("Arial", 9),
            bg="#FFFFFF", fg="#86868B",
        )
        self.status_label.pack(pady=(5, 0))

        # Install button
        self.install_btn = tk.Button(
            self.root, text="Install",
            font=("Arial", 12),
            bg="#007AFF", fg="#FFFFFF",
            activebackground="#0056CC",
            relief="flat", cursor="hand2",
            padx=60, pady=8,
            command=self._start_install,
        )
        self.install_btn.pack(pady=(15, 0))

        tk.Label(
            self.root, text="No Python required - everything is included",
            font=("Arial", 8),
            bg="#FFFFFF", fg="#AEAEB2",
        ).pack(side="bottom", pady=(0, 10))

    def _browse(self):
        path = filedialog.askdirectory(
            title="Choose save location",
            initialdir=os.path.join(os.path.expanduser("~"), "Documents"),
        )
        if path:
            self.save_dir = os.path.join(path, "FloatNote")
            self.path_entry.delete(0, tk.END)
            self.path_entry.insert(0, self.save_dir)

    def _set_progress(self, value, text):
        self.progress_bar.place(x=0, y=0, relheight=1, relwidth=value / 100)
        self.status_label.config(text=text)
        self.root.update_idletasks()

    def _start_install(self):
        if self.installing:
            return
        self.installing = True
        self.install_btn.config(state="disabled", bg="#AEAEB2")
        self.save_dir = self.path_entry.get().strip()
        if not self.save_dir:
            self.save_dir = DEFAULT_SAVE_DIR
        threading.Thread(target=self._install, daemon=True).start()

    def _install(self):
        try:
            # Step 1: Download Python embeddable
            if not os.path.exists(os.path.join(PYTHON_DIR, "python.exe")):
                self._set_progress(5, "Downloading Python runtime...")
                self._download_python()
            else:
                self._set_progress(20, "Python runtime found")

            # Step 2: Install pip
            self._set_progress(30, "Installing pip...")
            self._install_pip()

            # Step 3: Install dependencies
            self._set_progress(45, "Installing pystray...")
            self._install_deps()

            # Step 4: Create save directory
            self._set_progress(70, "Creating save directory...")
            os.makedirs(self.save_dir, exist_ok=True)

            # Step 5: Write settings
            self._set_progress(75, "Writing settings...")
            settings = {
                "hotkey": "ctrl+alt+n",
                "mode": "light",
                "auto_save": False,
                "save_dir": self.save_dir,
            }
            with open(os.path.join(SCRIPT_DIR, "settings.json"), "w", encoding="utf-8") as f:
                json.dump(settings, f, ensure_ascii=False, indent=2)

            # Step 6: Create shortcuts
            self._set_progress(85, "Creating shortcuts...")
            self._create_launcher()
            self._create_shortcut()

            self._set_progress(100, "Installation complete!")
            self.root.after(0, self._done)

        except Exception as e:
            self.root.after(0, lambda: self._failed(str(e)))

    def _download_python(self):
        zip_path = os.path.join(SCRIPT_DIR, "python-embed.zip")
        urllib.request.urlretrieve(PYTHON_EMBED_URL, zip_path)

        os.makedirs(PYTHON_DIR, exist_ok=True)
        with zipfile.ZipFile(zip_path, "r") as z:
            z.extractall(PYTHON_DIR)
        os.remove(zip_path)

        # Enable import site (needed for pip)
        pth_file = os.path.join(PYTHON_DIR, "python310._pth")
        if os.path.exists(pth_file):
            with open(pth_file, "r") as f:
                content = f.read()
            if "import site" not in content:
                with open(pth_file, "a") as f:
                    f.write("\nimport site\n")

    def _install_pip(self):
        pip_py = os.path.join(SCRIPT_DIR, "get-pip.py")
        python_exe = os.path.join(PYTHON_DIR, "python.exe")
        urllib.request.urlretrieve(GET_PIP_URL, pip_py)
        subprocess.run(
            [python_exe, pip_py, "--no-warn-script-location"],
            check=True, capture_output=True, cwd=SCRIPT_DIR,
        )
        os.remove(pip_py)

    def _install_deps(self):
        python_exe = os.path.join(PYTHON_DIR, "python.exe")
        subprocess.run(
            [python_exe, "-m", "pip", "install", "pystray", "pillow", "--no-warn-script-location"],
            check=True, capture_output=True, cwd=SCRIPT_DIR,
        )

    def _create_launcher(self):
        python_exe = os.path.join(PYTHON_DIR, "pythonw.exe")
        bat = (
            "@echo off\r\n"
            "chcp 437 > nul\r\n"
            f'cd /d "{SCRIPT_DIR}"\r\n'
            f'start "" "{python_exe}" main.py\r\n'
        )
        with open(os.path.join(SCRIPT_DIR, "FloatNote.bat"), "w") as f:
            f.write(bat)

    def _create_shortcut(self):
        bat_path = os.path.join(SCRIPT_DIR, "FloatNote.bat")
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        link_path = os.path.join(desktop, "FloatNote.lnk")

        vbs = (
            'Set ws = CreateObject("WScript.Shell")\n'
            f'Set lnk = ws.CreateShortcut("{link_path}")\n'
            f'lnk.TargetPath = "{bat_path}"\n'
            f'lnk.WorkingDirectory = "{SCRIPT_DIR}"\n'
            'lnk.Description = "FloatNote"\n'
            'lnk.Save'
        )
        vbs_path = os.path.join(SCRIPT_DIR, "_shortcut.vbs")
        with open(vbs_path, "w") as f:
            f.write(vbs)
        subprocess.run(["cscript", "//Nologo", vbs_path], capture_output=True)
        os.remove(vbs_path)

    def _done(self):
        if messagebox.askyesno("Done", "FloatNote installed!\n\nLaunch now?"):
            bat_path = os.path.join(SCRIPT_DIR, "FloatNote.bat")
            subprocess.Popen(["cmd", "/c", bat_path], cwd=SCRIPT_DIR)
        self.root.destroy()

    def _failed(self, error):
        messagebox.showerror("Error", f"Installation failed:\n\n{error}")
        self.install_btn.config(state="normal", bg="#007AFF")
        self.installing = False

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = Installer()
    app.run()
