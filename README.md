# FloatNote

A lightweight desktop sticky note app. Press a hotkey to instantly capture ideas.

## Quick Start

1. Install Python 3.8+ (with pip)
2. Install dependencies: `pip install pystray pillow`
3. Double click `start.bat`

## Project Structure

```
float_note/
├── main.py              # Main entry point
├── config.py            # Configuration
├── settings.py          # Settings (stored in ~/.floatnote/)
├── storage.py           # Note storage
├── sticky_note.py       # Sticky note window
├── resizer.py           # Window resize handler
├── start.bat            # Launcher
├── requirements.txt     # Dependencies
├── README.md            # This file
├── GUIDE.md             # English guide
├── GUIDE_CN.txt         # Chinese guide
├── build_full.bat       # Build standalone exe (Nuitka)
├── installer.py         # Auto-install with embedded Python
├── install.bat          # Run installer
└── pack.bat             # Package source for distribution
```

## Build Standalone EXE

```bash
build_full.bat
```

Creates a standalone `main.exe` in `nuitka_out/main.dist/` that doesn't need Python installed.

## Package for Friends

```bash
pack.bat
```

Creates `FloatNote.zip` with all source files. Friends need Python installed.

## Features

- Global hotkey (Ctrl+Alt+N, customizable)
- Pin/unpin on top
- Dark/light mode (synced across all windows)
- Multi-note support
- System tray
- Auto-save
- Search saved notes
- Copy to clipboard
- Font size adjustment (Ctrl+scroll)
- Window resize (all edges)
- Apple-style UI

## Version

v0.9.5
