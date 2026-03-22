"""
Folio — File Handler
Manages file open dialogs, reading, writing, and type detection.
"""

import gi
gi.require_version('Gtk', '4.0')
from gi.repository import Gtk, Gio, GLib
import os
import chardet


# Supported file extensions
SUPPORTED_EXTENSIONS = {'.txt', '.md', '.pdf', '.docx', '.doc'}

# MIME type to extension mapping
MIME_MAP = {
    'text/plain': '.txt',
    'text/markdown': '.md',
    'application/pdf': '.pdf',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document': '.docx',
    'application/msword': '.doc',
}


def detect_file_type(path):
    """Detect file type from extension. Returns 'txt', 'md', 'pdf', 'docx', or None."""
    ext = os.path.splitext(path)[1].lower()
    type_map = {
        '.txt': 'txt',
        '.md': 'md',
        '.pdf': 'pdf',
        '.docx': 'docx',
        '.doc': 'docx',  # Treat .doc same as .docx for opening
    }
    return type_map.get(ext)


def read_file(path):
    """
    Read a text file and return (content, encoding).
    For binary files (PDF, DOCX), returns (None, None) — they are read by viewers.
    """
    file_type = detect_file_type(path)

    if file_type in ('pdf', 'docx'):
        return None, None

    # Read text files
    try:
        with open(path, 'rb') as f:
            raw = f.read()

        # Detect encoding
        detection = chardet.detect(raw)
        encoding = detection.get('encoding', 'utf-8') or 'utf-8'

        content = raw.decode(encoding, errors='replace')
        return content, encoding.upper()
    except Exception as e:
        return f"Error reading file: {e}", "UTF-8"


def save_file(path, content, encoding="UTF-8"):
    """Save content to a file with the given encoding."""
    try:
        with open(path, 'w', encoding=encoding, errors='replace') as f:
            f.write(content)
        return True
    except Exception as e:
        print(f"Error saving file: {e}")
        return False


def create_file_filter():
    """Create a Gtk.FileFilter for supported file types."""
    filter_all = Gtk.FileFilter()
    filter_all.set_name("All Supported Files")
    filter_all.add_mime_type("text/plain")
    filter_all.add_mime_type("text/markdown")
    filter_all.add_mime_type("application/pdf")
    filter_all.add_mime_type("application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    filter_all.add_mime_type("application/msword")
    filter_all.add_pattern("*.txt")
    filter_all.add_pattern("*.md")
    filter_all.add_pattern("*.pdf")
    filter_all.add_pattern("*.docx")
    filter_all.add_pattern("*.doc")

    return filter_all


def create_individual_filters():
    """Create individual file filters for each type."""
    filters = []

    f_txt = Gtk.FileFilter()
    f_txt.set_name("Text Files (*.txt)")
    f_txt.add_pattern("*.txt")
    filters.append(f_txt)

    f_md = Gtk.FileFilter()
    f_md.set_name("Markdown Files (*.md)")
    f_md.add_pattern("*.md")
    filters.append(f_md)

    f_pdf = Gtk.FileFilter()
    f_pdf.set_name("PDF Files (*.pdf)")
    f_pdf.add_pattern("*.pdf")
    filters.append(f_pdf)

    f_doc = Gtk.FileFilter()
    f_doc.set_name("Word Documents (*.docx, *.doc)")
    f_doc.add_pattern("*.docx")
    f_doc.add_pattern("*.doc")
    filters.append(f_doc)

    f_all = Gtk.FileFilter()
    f_all.set_name("All Files")
    f_all.add_pattern("*")
    filters.append(f_all)

    return filters


def open_file_dialog(window, callback):
    """
    Show an open file dialog. Calls callback(file_path) when a file is selected.
    Uses Gtk.FileDialog (GTK 4.10+).
    """
    dialog = Gtk.FileDialog()
    dialog.set_title("Open File")

    # Build a Gio.ListStore of filters
    filter_store = Gio.ListStore.new(Gtk.FileFilter)
    filter_store.append(create_file_filter())
    for f in create_individual_filters():
        filter_store.append(f)
    dialog.set_filters(filter_store)

    def on_response(dialog, result):
        try:
            file = dialog.open_finish(result)
            if file:
                callback(file.get_path())
        except GLib.Error:
            pass  # Dialog was cancelled

    dialog.open(window, None, on_response)
