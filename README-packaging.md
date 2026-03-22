# Folio — Packaging Guide

## Building the `.deb` Package

```bash
cd /path/to/folio
bash build-deb.sh
```

This will:
1. Assemble the package directory structure
2. Run `dpkg-deb --build` to produce `target/folio_1.0_all.deb`
3. Print install instructions

## Installing

```bash
sudo dpkg -i target/folio_1.0_all.deb
```

If there are missing dependencies:
```bash
sudo apt install -f
```

After installation, Folio will:
- Be installed to `/opt/folio/`
- Create a virtual environment at `/opt/folio/venv/` with pip dependencies
- Install the app icon to `/usr/share/icons/hicolor/512x512/apps/folio.png`
- Appear in your Ubuntu application launcher

## Uninstalling

```bash
sudo dpkg -r folio
```

This will remove all installed files and the virtual environment.

## What's Included

| File | Install Location |
|------|-----------------|
| `app.py`, `window.py`, `file_handler.py` | `/opt/folio/` |
| `settings.py`, `preferences.py` | `/opt/folio/` |
| `style.css` | `/opt/folio/` |
| `run.sh` | `/opt/folio/` |
| `viewers/*.py` | `/opt/folio/viewers/` |
| `assets/icons/icon-512.png` | `/opt/folio/` → `/usr/share/icons/` |
| `folio.desktop` | `/usr/share/applications/` |

## Runtime Dependencies

All dependencies are declared in `debian/control` and will be checked during installation:

- `python3`, `python3-gi`, `python3-gi-cairo`
- `gir1.2-gtk-4.0`, `gir1.2-gtksource-5`
- `gir1.2-webkit2-4.1`, `gir1.2-poppler-0.18`
- `python3-venv`, `libreoffice-core`
