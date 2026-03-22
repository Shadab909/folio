"""
Folio — Text Editor Viewer (.txt files)
Uses GtkSource.View for editing with line numbers and syntax highlighting.
"""

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('GtkSource', '5')
from gi.repository import Gtk, GtkSource, Pango


class TxtEditor(Gtk.Box):
    """Text editor widget for .txt files using GtkSourceView."""

    def __init__(self, content="", encoding="UTF-8"):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)

        self.encoding = encoding
        self._unsaved = False
        self._change_handler_id = None

        # Create source buffer
        self.buffer = GtkSource.Buffer()
        self.buffer.set_text(content)

        # Apply a dark scheme
        sm = GtkSource.StyleSchemeManager.get_default()
        scheme = sm.get_scheme('Adwaita-dark') or sm.get_scheme('classic-dark')
        if scheme:
            self.buffer.set_style_scheme(scheme)

        # Create source view
        self.source_view = GtkSource.View(buffer=self.buffer)
        self.source_view.set_show_line_numbers(True)
        self.source_view.set_monospace(True)
        self.source_view.set_tab_width(4)
        self.source_view.set_auto_indent(True)
        self.source_view.set_highlight_current_line(True)
        self.source_view.set_top_margin(8)
        self.source_view.set_bottom_margin(8)
        self.source_view.set_left_margin(8)
        self.source_view.set_right_margin(8)

        # Always in edit mode for .txt
        self.source_view.set_editable(True)
        self.source_view.set_cursor_visible(True)

        # Scrolled window
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_vexpand(True)
        scrolled.set_hexpand(True)
        scrolled.set_child(self.source_view)
        self.append(scrolled)

        # Track changes
        self._change_handler_id = self.buffer.connect('changed', self._on_changed)

        # Mark as saved after initial load
        self._unsaved = False

    def _on_changed(self, buffer):
        if self.source_view.get_editable():
            self._unsaved = True

    def set_editing(self, enabled):
        """Toggle editing mode on/off."""
        self.source_view.set_editable(enabled)
        self.source_view.set_cursor_visible(enabled)

    def is_editing(self):
        return self.source_view.get_editable()

    def get_content(self):
        """Return current buffer text."""
        start = self.buffer.get_start_iter()
        end = self.buffer.get_end_iter()
        return self.buffer.get_text(start, end, True)

    def get_cursor_position(self):
        """Return (line, column) tuple."""
        mark = self.buffer.get_insert()
        iter_ = self.buffer.get_iter_at_mark(mark)
        line = iter_.get_line() + 1
        col = iter_.get_line_offset() + 1
        return (line, col)

    def is_unsaved(self):
        return self._unsaved

    def mark_saved(self):
        self._unsaved = False

    def get_file_type(self):
        return "txt"
