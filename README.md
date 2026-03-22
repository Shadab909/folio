<div align="center">
  <img src="assets/icons/icon-64.png" width="80">
  <h1>Folio</h1>
  <p><strong>A native GTK4 tabbed text editor and document viewer for Linux.</strong></p>
  <p>
    <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg"></a>
    <img src="https://img.shields.io/badge/platform-Ubuntu%2024.04-orange.svg">
    <img src="https://img.shields.io/badge/GTK-4.0-blue.svg">
    <a href="https://github.com/Shadab909/folio/releases"><img src="https://img.shields.io/github/v/release/Shadab909/folio"></a>
  </p>
  <p>Folio lets you open, view, and edit multiple file formats in a clean, modern tabbed interface with dark theme support, preferences, and <code>.deb</code> packaging.</p>
</div>

---

## ✨ Features

- **Multi-format support** — `.txt`, `.md`, `.docx`, `.doc`, and `.pdf` in one app
- **Tabbed interface** — Open multiple files side by side with horizontal or wrapped tabs
- **4 color themes** — Catppuccin Mocha, Catppuccin Latte, Tokyo Night, Nord
- **Markdown rendering** — Rich preview with headings, bold, italic, links, code blocks
- **DOCX styled view** — Preserves fonts, colors, alignment; edit and save in-place
- **PDF viewer** — Lazy-rendered pages, zoom, fit-to-width, page navigation
- **Preferences** — Font, line numbers, word wrap, tab width, auto-indent, themes
- **Keyboard shortcuts** — Ctrl+O/S/W/E/T/Q/,
- **File sidebar** — Toggleable file list panel
- **Unsaved changes dialog** — Save / Discard / Cancel on close
- **"Open With" support** — Registered for all supported MIME types
- **`.deb` packaging** — One-command build and install

---

## 📸 Screenshots

| Full Screen | Edit Mode | Preferences |
|:-----------:|:---------:|:-----------:|
| ![Full Screen](assets/screenshots/full_screen.png) | ![Edit Mode](assets/screenshots/edit_mode.png) | ![Preferences](assets/screenshots/prefernces.png) |

---

## 📦 Supported Formats

| Format | View | Edit | Engine |
|--------|:----:|:----:|--------|
| `.txt` | ✅ | ✅ | GtkSourceView 5 (always editable) |
| `.md`  | ✅ | ✅ | Rich rendered preview ↔ raw edit toggle |
| `.docx`| ✅ | ✅ | Styled view with formatting preservation |
| `.doc` | ✅ | ✅ | Auto-converted via LibreOffice CLI |
| `.pdf` | ✅ | — | Poppler lazy rendering (read-only) |

---

## 🚀 Installation

### Option 1 — Direct `.deb` install (recommended)
```bash
wget https://github.com/Shadab909/folio/releases/latest/download/folio_1.0_all.deb
sudo dpkg -i folio_1.0_all.deb
```

If you hit dependency errors, run:
```bash
sudo apt --fix-broken install
```

Folio will appear in your application launcher after install.

---

### Option 2 — Run from source
```bash
# 1. Clone the repo
git clone https://github.com/Shadab909/folio.git
cd folio

# 2. Install dependencies and create venv
bash setup.sh

# 3. Run
bash run.sh
```

### Uninstall
```bash
sudo dpkg -r folio
```


## ⌨️ Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl+O` | Open file |
| `Ctrl+S` | Save current file |
| `Ctrl+W` | Close current tab |
| `Ctrl+E` | Toggle edit mode (md/docx) |
| `Ctrl+T` | New empty `.txt` file |
| `Ctrl+,` | Open Preferences |
| `Ctrl+Q` | Quit |

---

## 🎨 Themes

Switch themes live from **Preferences (⚙)**:

- **Catppuccin Mocha** — Warm dark (default)
- **Catppuccin Latte** — Clean light
- **Tokyo Night** — Deep blue dark
- **Nord** — Cool dark

---

## 🛠 Requirements

- Ubuntu 22.04+ / Linux with GTK4
- Python 3.10+
- GTK4, GtkSourceView 5, Poppler GIR bindings
- LibreOffice CLI (for `.doc` conversion)

All dependencies are installed automatically via `setup.sh` or the `.deb` package.

---

## 📋 Packaging

See [README-packaging.md](README-packaging.md) for detailed `.deb` build instructions.

---

## 📄 License

MIT
