#!/usr/bin/env python3
"""
Folio — A Tabbed Text Editor & Document Viewer
Entry point. Sets up Gtk.Application, loads CSS, registers keyboard shortcuts.
Supports opening files from command-line and "Open With" menu.
"""

import sys
import os
import gi

gi.require_version('Gtk', '4.0')
from gi.repository import Gtk, Gdk, Gio, GLib

from window import FolioWindow


class FolioApp(Gtk.Application):
    """Main Folio application."""

    def __init__(self):
        super().__init__(
            application_id='com.folio.editor',
            flags=Gio.ApplicationFlags.HANDLES_OPEN,
        )
        self.win = None

    def do_activate(self):
        """Called when the application is activated (no files)."""
        self._ensure_window()
        self.win.present()

    def do_open(self, files, n_files, hint):
        """Called when files are passed via command-line or 'Open With'."""
        self._ensure_window()
        self.win.present()
        for gfile in files:
            path = gfile.get_path()
            if path:
                self.win.open_file(path)

    def _ensure_window(self):
        """Create the window if it doesn't exist yet."""
        if not self.win:
            self.win = FolioWindow(self)
            self._load_css()
            self._setup_shortcuts()
            self.win.start_status_timer()

    def _load_css(self):
        """Load the custom CSS stylesheet."""
        css_provider = Gtk.CssProvider()
        css_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'style.css')
        css_provider.load_from_path(css_path)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(),
            css_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

    def _setup_shortcuts(self):
        """Register keyboard shortcuts."""
        # Ctrl+O — Open file
        action_open = Gio.SimpleAction.new('open', None)
        action_open.connect('activate', lambda a, p: self.win.action_open())
        self.add_action(action_open)
        self.set_accels_for_action('app.open', ['<Control>o'])

        # Ctrl+S — Save
        action_save = Gio.SimpleAction.new('save', None)
        action_save.connect('activate', lambda a, p: self.win.action_save())
        self.add_action(action_save)
        self.set_accels_for_action('app.save', ['<Control>s'])

        # Ctrl+W — Close tab
        action_close = Gio.SimpleAction.new('close-tab', None)
        action_close.connect('activate', lambda a, p: self.win.action_close_tab())
        self.add_action(action_close)
        self.set_accels_for_action('app.close-tab', ['<Control>w'])

        # Ctrl+E — Toggle editing
        action_edit = Gio.SimpleAction.new('toggle-edit', None)
        action_edit.connect('activate', lambda a, p: self.win.action_toggle_edit())
        self.add_action(action_edit)
        self.set_accels_for_action('app.toggle-edit', ['<Control>e'])

        # Ctrl+Q — Quit
        action_quit = Gio.SimpleAction.new('quit', None)
        action_quit.connect('activate', lambda a, p: self.win.action_quit())
        self.add_action(action_quit)
        self.set_accels_for_action('app.quit', ['<Control>q'])

        # Ctrl+T — New file
        action_new = Gio.SimpleAction.new('new-file', None)
        action_new.connect('activate', lambda a, p: self.win.action_new_file())
        self.add_action(action_new)
        self.set_accels_for_action('app.new-file', ['<Control>t'])

        # Ctrl+, — Preferences
        action_prefs = Gio.SimpleAction.new('preferences', None)
        action_prefs.connect('activate', lambda a, p: self.win.action_preferences())
        self.add_action(action_prefs)
        self.set_accels_for_action('app.preferences', ['<Control>comma'])


def main():
    app = FolioApp()
    return app.run(sys.argv)


if __name__ == '__main__':
    sys.exit(main())
