"""
Folio — Settings Module
Manages application preferences with JSON persistence.
Settings are stored at ~/.config/folio/settings.json
"""

import json
import os

# Default settings
DEFAULTS = {
    'color_theme': 'catppuccin-mocha',
    'tab_layout': 'horizontal',       # 'horizontal' or 'wrapped'
    'font_family': 'Monospace',
    'font_size': 13,
    'show_line_numbers': True,
    'word_wrap': False,
    'tab_width': 4,
    'highlight_current_line': True,
    'auto_indent': True,
}

# Available themes with display names
THEMES = {
    'catppuccin-mocha': 'Catppuccin Mocha (Dark)',
    'catppuccin-latte': 'Catppuccin Latte (Light)',
    'tokyo-night':      'Tokyo Night (Dark Blue)',
    'nord':             'Nord (Cool Dark)',
}

_CONFIG_DIR = os.path.expanduser('~/.config/folio')
_CONFIG_FILE = os.path.join(_CONFIG_DIR, 'settings.json')

# In-memory cache
_settings = None
_listeners = []


def _ensure_dir():
    os.makedirs(_CONFIG_DIR, exist_ok=True)


def load():
    """Load settings from disk, falling back to defaults."""
    global _settings
    _settings = dict(DEFAULTS)
    if os.path.isfile(_CONFIG_FILE):
        try:
            with open(_CONFIG_FILE, 'r') as f:
                data = json.load(f)
            if isinstance(data, dict):
                for key in DEFAULTS:
                    if key in data:
                        _settings[key] = data[key]
        except (json.JSONDecodeError, OSError) as e:
            print(f"[Settings] Error reading config: {e}")
    return _settings


def save():
    """Persist current settings to disk."""
    _ensure_dir()
    try:
        with open(_CONFIG_FILE, 'w') as f:
            json.dump(_settings, f, indent=2)
    except OSError as e:
        print(f"[Settings] Error writing config: {e}")


def get(key):
    """Get a setting value."""
    if _settings is None:
        load()
    return _settings.get(key, DEFAULTS.get(key))


def set_value(key, value):
    """Set a setting value, save, and notify listeners."""
    if _settings is None:
        load()
    if _settings.get(key) != value:
        _settings[key] = value
        save()
        _notify_listeners(key, value)


def get_all():
    """Return all settings as a dict."""
    if _settings is None:
        load()
    return dict(_settings)


def add_listener(callback):
    """Register a callback(key, value) for setting changes."""
    _listeners.append(callback)


def remove_listener(callback):
    """Unregister a listener."""
    if callback in _listeners:
        _listeners.remove(callback)


def _notify_listeners(key, value):
    for cb in _listeners:
        try:
            cb(key, value)
        except Exception as e:
            print(f"[Settings] Listener error: {e}")
