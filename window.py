"""
Folio — Main Window
The primary application window with titlebar, toolbar, tabs,
toggleable sidebar, and status bar.
"""

import gi
gi.require_version('Gtk', '4.0')
from gi.repository import Gtk, Gdk, GLib, Pango
import os

from file_handler import detect_file_type, read_file, save_file, open_file_dialog
from viewers.txt_editor import TxtEditor
from viewers.pdf_viewer import PdfViewer
from viewers.md_viewer import MdViewer
from viewers.doc_viewer import DocViewer
import settings
from preferences import PreferencesDialog


# Badge config per file type
BADGE_CONFIG = {
    'txt':  {'label': 'TXT', 'css': 'tab-badge-txt',  'sidebar_css': 'sidebar-icon-txt'},
    'pdf':  {'label': 'PDF', 'css': 'tab-badge-pdf',  'sidebar_css': 'sidebar-icon-pdf'},
    'md':   {'label': 'MD',  'css': 'tab-badge-md',   'sidebar_css': 'sidebar-icon-md'},
    'docx': {'label': 'DOC', 'css': 'tab-badge-docx', 'sidebar_css': 'sidebar-icon-docx'},
}


class FolioWindow(Gtk.ApplicationWindow):
    """Main Folio application window."""

    def __init__(self, app):
        super().__init__(application=app, title="Folio")
        self.set_default_size(900, 640)

        # Load settings
        settings.load()

        # Set window icon
        icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 'assets', 'icons', 'icon-512.png')
        if not os.path.isfile(icon_path):
            # Installed location
            icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                     'icon-512.png')
        if os.path.isfile(icon_path):
            try:
                from gi.repository import GdkPixbuf
                pixbuf = GdkPixbuf.Pixbuf.new_from_file(icon_path)
                texture = Gdk.Texture.new_for_pixbuf(pixbuf)
                self.set_icon(texture) if hasattr(self, 'set_icon') else None
            except Exception:
                pass

        # Track open tabs
        self.tabs = []
        self._sidebar_visible = False

        # Build the UI
        self._build_ui()

        # Apply initial settings
        self._apply_theme(settings.get('color_theme'))
        self._apply_tab_layout(settings.get('tab_layout'))

        # Listen for settings changes
        settings.add_listener(self._on_setting_changed)

        # Update initial state
        self._update_ui_state()

    # ── UI Construction ──────────────────────────────────────

    def _build_ui(self):
        """Build the complete window layout."""
        self.main_vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.set_child(self.main_vbox)

        # Header bar
        self._build_header_bar()

        # Toolbar
        self._build_toolbar()

        # Content area (sidebar + notebook)
        self._build_content_area()

        # Status bar
        self._build_status_bar()

    def _build_header_bar(self):
        """Create the header bar with centered title."""
        self.header_bar = Gtk.HeaderBar()
        self.header_bar.set_show_title_buttons(True)

        title_label = Gtk.Label(label="Folio")
        title_label.add_css_class('title')
        self.header_bar.set_title_widget(title_label)

        self.set_titlebar(self.header_bar)

    def _build_toolbar(self):
        """Create the toolbar with Open, Save, sidebar toggle, and edit toggle."""
        toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        toolbar.add_css_class('toolbar')

        # Left side buttons
        left_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)

        # Open button
        open_btn = Gtk.Button()
        open_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        open_icon = Gtk.Label(label="⊕")
        open_text = Gtk.Label(label="Open")
        open_box.append(open_icon)
        open_box.append(open_text)
        open_btn.set_child(open_box)
        open_btn.connect('clicked', self._on_open_clicked)
        left_box.append(open_btn)

        # Save button
        self.save_btn = Gtk.Button()
        save_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        save_icon = Gtk.Label(label="✓")
        save_icon.add_css_class('toolbar-save-icon')
        save_text = Gtk.Label(label="Save")
        save_box.append(save_icon)
        save_box.append(save_text)
        self.save_btn.set_child(save_box)
        self.save_btn.set_sensitive(False)
        self.save_btn.connect('clicked', self._on_save_clicked)
        left_box.append(self.save_btn)

        # Sidebar toggle button
        self.sidebar_toggle_btn = Gtk.ToggleButton()
        sidebar_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        sidebar_icon = Gtk.Label(label="☰")
        sidebar_text = Gtk.Label(label="Files")
        sidebar_box.append(sidebar_icon)
        sidebar_box.append(sidebar_text)
        self.sidebar_toggle_btn.set_child(sidebar_box)
        self.sidebar_toggle_btn.set_active(False)
        self.sidebar_toggle_btn.connect('toggled', self._on_sidebar_toggled)
        left_box.append(self.sidebar_toggle_btn)

        toolbar.append(left_box)

        # Spacer
        spacer = Gtk.Box()
        spacer.set_hexpand(True)
        toolbar.append(spacer)

        # Right side: edit button + preferences button
        right_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)

        # Right side: edit toggle button (replaces Gtk.Switch to avoid animation race)
        self.edit_btn = Gtk.Button(label="👁 View")
        self.edit_btn.add_css_class('edit-toggle-btn')
        self.edit_btn.set_valign(Gtk.Align.CENTER)
        self.edit_btn.connect('clicked', self._on_edit_btn_clicked)
        self.edit_btn.set_visible(False)
        right_box.append(self.edit_btn)

        # Preferences button
        prefs_btn = Gtk.Button(label="⚙")
        prefs_btn.set_tooltip_text("Preferences (Ctrl+,)")
        prefs_btn.connect('clicked', self._on_prefs_clicked)
        right_box.append(prefs_btn)

        toolbar.append(right_box)



        self.main_vbox.append(toolbar)

    def _build_content_area(self):
        """Create the sidebar + notebook content area."""
        # Vertical container for flowbox-tabs + content
        self.notebook_vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.notebook_vbox.set_vexpand(True)
        self.notebook_vbox.set_hexpand(True)

        # Custom FlowBox tab bar (used in wrapped mode)
        self.flowbox_tab_bar = Gtk.FlowBox()
        self.flowbox_tab_bar.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.flowbox_tab_bar.set_homogeneous(False)
        self.flowbox_tab_bar.set_max_children_per_line(50)
        self.flowbox_tab_bar.set_min_children_per_line(1)
        self.flowbox_tab_bar.add_css_class('flowbox-tab-bar')
        self.flowbox_tab_bar.set_visible(False)
        self.flowbox_tab_bar.connect('child-activated', self._on_flowbox_tab_activated)
        self.notebook_vbox.append(self.flowbox_tab_bar)

        self.content_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        self.content_box.set_vexpand(True)
        self.content_box.set_hexpand(True)

        # Sidebar (hidden by default)
        self.sidebar_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.sidebar_box.add_css_class('sidebar')
        self.sidebar_box.set_size_request(180, -1)
        self.sidebar_box.set_visible(False)

        sidebar_header = Gtk.Label(label="FILES")
        sidebar_header.add_css_class('sidebar-header')
        sidebar_header.set_halign(Gtk.Align.START)
        self.sidebar_box.append(sidebar_header)

        self.sidebar_list = Gtk.ListBox()
        self.sidebar_list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.sidebar_list.connect('row-selected', self._on_sidebar_row_selected)

        sidebar_scroll = Gtk.ScrolledWindow()
        sidebar_scroll.set_vexpand(True)
        sidebar_scroll.set_child(self.sidebar_list)
        self.sidebar_box.append(sidebar_scroll)

        self.content_box.append(self.sidebar_box)

        # Notebook (tabs)
        self.notebook = Gtk.Notebook()
        self.notebook.set_hexpand(True)
        self.notebook.set_vexpand(True)
        self.notebook.set_show_border(False)
        self.notebook.set_scrollable(True)
        self.notebook.connect('switch-page', self._on_tab_switched)
        self.content_box.append(self.notebook)

        self.notebook_vbox.append(self.content_box)
        self.main_vbox.append(self.notebook_vbox)

    def _build_status_bar(self):
        """Create the status bar at the bottom."""
        self.status_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        self.status_bar.add_css_class('status-bar')

        # Save state dot + text
        self.status_dot = Gtk.Label(label="●")
        self.status_dot.add_css_class('status-dot')
        self.status_dot.add_css_class('status-dot-saved')
        self.status_bar.append(self.status_dot)

        self.status_save_text = Gtk.Label(label="")
        self.status_save_text.add_css_class('status-save-text')
        self.status_bar.append(self.status_save_text)

        # Cursor position
        self.status_cursor = Gtk.Label(label="")
        self.status_cursor.add_css_class('status-cursor')
        self.status_bar.append(self.status_cursor)

        # Encoding
        self.status_encoding = Gtk.Label(label="")
        self.status_encoding.add_css_class('status-encoding')
        self.status_bar.append(self.status_encoding)

        # Spacer
        spacer = Gtk.Box()
        spacer.set_hexpand(True)
        self.status_bar.append(spacer)

        # Filename (right-aligned)
        self.status_filename = Gtk.Label(label="")
        self.status_filename.add_css_class('status-filename')
        self.status_bar.append(self.status_filename)

        self.main_vbox.append(self.status_bar)

    # ── Tab Label Creation ───────────────────────────────────

    def _create_tab_label(self, filename, file_type, tab_index):
        """Create a custom tab label with badge, filename, and close button."""
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        box.add_css_class('tab-label-box')

        # Unsaved dot (hidden initially)
        unsaved_dot = Gtk.Label(label="●")
        unsaved_dot.add_css_class('tab-unsaved-dot')
        unsaved_dot.set_visible(False)
        box.append(unsaved_dot)

        # File type badge
        badge_cfg = BADGE_CONFIG.get(file_type, BADGE_CONFIG['txt'])
        badge = Gtk.Label(label=badge_cfg['label'])
        badge.add_css_class('tab-badge')
        badge.add_css_class(badge_cfg['css'])
        box.append(badge)

        # Filename
        name_label = Gtk.Label(label=filename)
        name_label.add_css_class('tab-filename')
        box.append(name_label)

        # Close button
        close_btn = Gtk.Button(label="×")
        close_btn.add_css_class('tab-close-btn')
        close_btn.connect('clicked', self._on_tab_close_clicked, tab_index)
        box.append(close_btn)

        # Store references
        box._unsaved_dot = unsaved_dot
        box._name_label = name_label

        return box

    def _create_sidebar_row(self, filename, file_type):
        """Create a sidebar list row for a file."""
        row_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)

        badge_cfg = BADGE_CONFIG.get(file_type, BADGE_CONFIG['txt'])
        icon = Gtk.Label(label=badge_cfg['label'][0])
        icon.add_css_class('sidebar-icon')
        icon.add_css_class(badge_cfg['sidebar_css'])
        row_box.append(icon)

        name_label = Gtk.Label(label=filename)
        name_label.add_css_class('sidebar-filename')
        name_label.set_halign(Gtk.Align.START)
        row_box.append(name_label)

        row = Gtk.ListBoxRow()
        row.set_child(row_box)
        return row

    # ── File Operations ──────────────────────────────────────

    def open_file(self, path):
        """Open a file and create a new tab for it."""
        # Check if already open
        for i, tab in enumerate(self.tabs):
            if tab['path'] == path:
                self.notebook.set_current_page(i)
                return

        file_type = detect_file_type(path)
        if not file_type:
            return

        filename = os.path.basename(path)

        # Create the appropriate viewer
        viewer = None
        encoding = "UTF-8"

        if file_type == 'txt':
            content, encoding = read_file(path)
            viewer = TxtEditor(content=content or "", encoding=encoding or "UTF-8")
        elif file_type == 'pdf':
            viewer = PdfViewer(file_path=path)
        elif file_type == 'md':
            content, encoding = read_file(path)
            viewer = MdViewer(content=content or "", encoding=encoding or "UTF-8")
        elif file_type == 'docx':
            viewer = DocViewer(file_path=path, encoding="UTF-8")

        if not viewer:
            return

        self._add_tab(path, filename, file_type, viewer, encoding)

    def _add_tab(self, path, filename, file_type, viewer, encoding="UTF-8"):
        """Internal: add a viewer as a tab."""
        tab_index = len(self.tabs)

        self.tabs.append({
            'path': path,
            'viewer': viewer,
            'file_type': file_type,
            'encoding': encoding or "UTF-8",
            'filename': filename,
        })

        tab_label = self._create_tab_label(filename, file_type, tab_index)
        self.notebook.append_page(viewer, tab_label)
        self.notebook.set_current_page(tab_index)

        # Add to sidebar
        row = self._create_sidebar_row(filename, file_type)
        self.sidebar_list.append(row)
        self.sidebar_list.select_row(row)

        # Apply editor settings to new viewer
        self._apply_editor_settings(viewer, file_type)

        # Sync FlowBox tab bar
        self._rebuild_flowbox_tabs()

        self._update_ui_state()

    def new_file(self):
        """Create a new untitled .txt file (Ctrl+T)."""
        # Find a unique name
        n = 1
        while True:
            name = f"Untitled{'' if n == 1 else f' {n}'}.txt"
            path = os.path.join('/tmp', name)
            if not any(t['filename'] == name for t in self.tabs):
                break
            n += 1

        viewer = TxtEditor(content="", encoding="UTF-8")
        self._add_tab(path, name, 'txt', viewer, 'UTF-8')

    def _close_tab(self, index):
        """Close tab at the given index, prompting if unsaved."""
        if index < 0 or index >= len(self.tabs):
            return

        tab = self.tabs[index]
        viewer = tab['viewer']

        # Check for unsaved changes
        if tab['file_type'] != 'pdf' and viewer.is_unsaved():
            self._show_unsaved_dialog(index)
            return

        self._force_close_tab(index)

    def _force_close_tab(self, index):
        """Close a tab without checking for unsaved changes."""
        if index < 0 or index >= len(self.tabs):
            return

        self.notebook.remove_page(index)
        self.tabs.pop(index)

        # Remove sidebar row
        row = self.sidebar_list.get_row_at_index(index)
        if row:
            self.sidebar_list.remove(row)

        self._rebuild_tab_close_handlers()
        self._rebuild_flowbox_tabs()
        self._update_ui_state()

    def _show_unsaved_dialog(self, tab_index):
        """Show a dialog asking to save or discard unsaved changes."""
        tab = self.tabs[tab_index]
        dialog = Gtk.MessageDialog(
            transient_for=self,
            modal=True,
            message_type=Gtk.MessageType.QUESTION,
            text=f"Save changes to {tab['filename']}?",
            secondary_text="Your changes will be lost if you don't save them.",
        )
        dialog.add_button("Cancel", Gtk.ResponseType.CANCEL)
        dialog.add_button("Discard", Gtk.ResponseType.REJECT)
        dialog.add_button("Save", Gtk.ResponseType.ACCEPT)

        def on_response(dlg, response):
            dlg.destroy()
            if response == Gtk.ResponseType.ACCEPT:
                # Save then close
                self._save_tab(tab_index)
                self._force_close_tab(tab_index)
            elif response == Gtk.ResponseType.REJECT:
                # Discard and close
                self._force_close_tab(tab_index)
            # Cancel = do nothing

        dialog.connect('response', on_response)
        dialog.present()

    def _rebuild_tab_close_handlers(self):
        """Reconnect close buttons after tab reordering."""
        for i in range(self.notebook.get_n_pages()):
            tab_label = self.notebook.get_tab_label(self.notebook.get_nth_page(i))
            if tab_label:
                child = tab_label.get_last_child()
                while child:
                    if isinstance(child, Gtk.Button) and 'tab-close-btn' in (child.get_css_classes() or []):
                        child.connect('clicked', self._on_tab_close_clicked, i)
                        break
                    child = child.get_prev_sibling()

    def _save_tab(self, index):
        """Save a specific tab by index."""
        if index < 0 or index >= len(self.tabs):
            return

        tab = self.tabs[index]
        viewer = tab['viewer']

        if tab['file_type'] == 'pdf':
            return

        content = viewer.get_content()
        if content is None:
            return

        # Use format-preserving save for docx files
        if tab['file_type'] == 'docx':
            success = viewer.save_docx(tab['path'])
        else:
            success = save_file(tab['path'], content, tab['encoding'])
        if success:
            viewer.mark_saved()
            self._update_ui_state()

    def _save_current_file(self):
        """Save the currently active file."""
        index = self.notebook.get_current_page()
        self._save_tab(index)

    # ── UI State Management ──────────────────────────────────

    def _update_ui_state(self):
        """Update all UI elements based on current tab state."""
        index = self.notebook.get_current_page()

        if index < 0 or len(self.tabs) == 0:
            self.save_btn.set_sensitive(False)
            self.edit_btn.set_visible(False)

            self.status_dot.set_visible(False)
            self.status_save_text.set_label("")
            self.status_cursor.set_label("")
            self.status_encoding.set_label("")
            self.status_filename.set_label("")
            return

        tab = self.tabs[index]
        viewer = tab['viewer']
        file_type = tab['file_type']
        is_pdf = file_type == 'pdf'
        is_txt = file_type == 'txt'

        # Edit toggle: hide for txt (always editing) and pdf (always readonly)
        self.edit_btn.set_visible(not is_pdf and not is_txt)


        # Update edit button label to reflect current state
        if not is_pdf and not is_txt:
            if viewer.is_editing():
                self.edit_btn.set_label("✏ Editing")
                self.edit_btn.remove_css_class('edit-btn-view')
                self.edit_btn.add_css_class('edit-btn-edit')
            else:
                self.edit_btn.set_label("👁 View")
                self.edit_btn.remove_css_class('edit-btn-edit')
                self.edit_btn.add_css_class('edit-btn-view')

        # Save button — always enabled for txt (always editing)
        if is_pdf:
            self.save_btn.set_sensitive(False)
        elif is_txt:
            self.save_btn.set_sensitive(True)
        else:
            self.save_btn.set_sensitive(viewer.is_editing())

        # Status bar
        self.status_dot.set_visible(True)

        for cls in ['status-dot-unsaved', 'status-dot-saved', 'status-dot-pdf']:
            self.status_dot.remove_css_class(cls)
        for cls in ['status-save-unsaved', 'status-save-saved', 'status-save-readonly']:
            self.status_save_text.remove_css_class(cls)

        if is_pdf:
            self.status_dot.add_css_class('status-dot-pdf')
            self.status_save_text.set_label("PDF")
            self.status_save_text.add_css_class('status-save-readonly')
            cursor_info = viewer.get_page_info()
            self.status_cursor.set_label(cursor_info if cursor_info else "")
        elif viewer.is_editing() and viewer.is_unsaved():
            self.status_dot.add_css_class('status-dot-unsaved')
            self.status_save_text.set_label("unsaved changes")
            self.status_save_text.add_css_class('status-save-unsaved')
        elif viewer.is_editing():
            self.status_dot.add_css_class('status-dot-saved')
            self.status_save_text.set_label("saved")
            self.status_save_text.add_css_class('status-save-saved')
        else:
            self.status_dot.add_css_class('status-dot-saved')
            self.status_save_text.set_label("read-only")
            self.status_save_text.add_css_class('status-save-readonly')

        # Cursor position
        if not is_pdf:
            pos = viewer.get_cursor_position()
            if pos:
                self.status_cursor.set_label(f"Ln {pos[0]}, Col {pos[1]}")
            else:
                self.status_cursor.set_label("")

        # Encoding
        self.status_encoding.set_label(tab.get('encoding', 'UTF-8'))

        # Filename
        self.status_filename.set_label(tab['filename'])

        # Tab unsaved dots
        self._update_tab_unsaved_dots()


    def _update_tab_unsaved_dots(self):
        """Update unsaved indicator dots on all tabs."""
        for i, tab in enumerate(self.tabs):
            page = self.notebook.get_nth_page(i)
            if page:
                tab_label = self.notebook.get_tab_label(page)
                if tab_label and hasattr(tab_label, '_unsaved_dot'):
                    tab_label._unsaved_dot.set_visible(tab['viewer'].is_unsaved())

    # ── Signal Handlers ──────────────────────────────────────

    def _on_open_clicked(self, btn):
        open_file_dialog(self, self.open_file)

    def _on_save_clicked(self, btn):
        self._save_current_file()

    def _on_edit_btn_clicked(self, btn):
        """Toggle editing for the current tab — direct click, no animation."""
        index = self.notebook.get_current_page()
        if index < 0 or index >= len(self.tabs):
            return
        tab = self.tabs[index]
        if tab['file_type'] in ('pdf', 'txt'):
            return
        new_state = not tab['viewer'].is_editing()
        tab['viewer'].set_editing(new_state)
        self._update_ui_state()

    def _on_tab_switched(self, notebook, page, page_num):
        row = self.sidebar_list.get_row_at_index(page_num)
        if row:
            self.sidebar_list.select_row(row)
        self._update_ui_state()

    def _on_sidebar_row_selected(self, listbox, row):
        if row:
            index = row.get_index()
            if index >= 0 and index < self.notebook.get_n_pages():
                self.notebook.set_current_page(index)

    def _on_sidebar_toggled(self, btn):
        """Toggle sidebar visibility."""
        self._sidebar_visible = btn.get_active()
        self.sidebar_box.set_visible(self._sidebar_visible)

    def _on_tab_close_clicked(self, btn, index):
        self._close_tab(index)

    # ── Public Actions (for keyboard shortcuts) ──────────────

    def action_open(self):
        open_file_dialog(self, self.open_file)

    def action_save(self):
        self._save_current_file()

    def action_close_tab(self):
        index = self.notebook.get_current_page()
        if index >= 0:
            self._close_tab(index)

    def action_toggle_edit(self):
        self._on_edit_btn_clicked(self.edit_btn)

    def action_new_file(self):
        self.new_file()

    def action_quit(self):
        self.get_application().quit()

    # ── Periodic status update ───────────────────────────────

    def start_status_timer(self):
        GLib.timeout_add(500, self._status_tick)

    def _status_tick(self):
        self._update_ui_state()
        return True

    # ── Settings / Theme Management ──────────────────────────

    def _apply_theme(self, theme_name):
        """Apply a theme CSS class to the window."""
        for t in settings.THEMES:
            self.remove_css_class(f'theme-{t}')
        self.add_css_class(f'theme-{theme_name}')

    def _apply_tab_layout(self, layout):
        """Switch between native notebook tabs (horizontal) and FlowBox tabs (wrapped)."""
        if layout == 'wrapped':
            self.notebook.set_show_tabs(False)
            self.flowbox_tab_bar.set_visible(True)
            self._rebuild_flowbox_tabs()
        else:
            self.notebook.set_show_tabs(True)
            self.notebook.set_scrollable(True)
            self.flowbox_tab_bar.set_visible(False)

    def _rebuild_flowbox_tabs(self):
        """Rebuild the FlowBox tab bar from current tabs."""
        # Clear existing children
        while True:
            child = self.flowbox_tab_bar.get_child_at_index(0)
            if child is None:
                break
            self.flowbox_tab_bar.remove(child)

        current = self.notebook.get_current_page()

        for i, tab in enumerate(self.tabs):
            box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
            box.add_css_class('flowbox-tab')

            badge_cfg = BADGE_CONFIG.get(tab['file_type'], BADGE_CONFIG['txt'])
            badge = Gtk.Label(label=badge_cfg['label'])
            badge.add_css_class('tab-badge')
            badge.add_css_class(badge_cfg['css'])
            box.append(badge)

            name = Gtk.Label(label=tab['filename'])
            name.add_css_class('tab-filename')
            box.append(name)

            close_btn = Gtk.Button(label="\u00d7")
            close_btn.add_css_class('tab-close-btn')
            close_btn.connect('clicked', self._on_tab_close_clicked, i)
            box.append(close_btn)

            self.flowbox_tab_bar.insert(box, -1)

            if i == current:
                fb_child = self.flowbox_tab_bar.get_child_at_index(i)
                if fb_child:
                    self.flowbox_tab_bar.select_child(fb_child)

    def _on_flowbox_tab_activated(self, flowbox, child):
        """When a FlowBox tab is clicked, switch the notebook page."""
        index = child.get_index()
        if 0 <= index < len(self.tabs):
            self.notebook.set_current_page(index)

    def _apply_editor_settings(self, viewer, file_type):
        """Apply current editor settings to a viewer."""
        if file_type in ('txt', 'md', 'docx'):
            sv = None
            if file_type == 'txt' and hasattr(viewer, 'source_view'):
                sv = viewer.source_view
            elif file_type == 'md' and hasattr(viewer, 'source_view'):
                sv = viewer.source_view
            elif file_type == 'docx' and hasattr(viewer, 'source_view'):
                sv = viewer.source_view

            if sv:
                sv.set_show_line_numbers(settings.get('show_line_numbers'))
                sv.set_tab_width(settings.get('tab_width'))
                sv.set_auto_indent(settings.get('auto_indent'))
                sv.set_highlight_current_line(settings.get('highlight_current_line'))
                if settings.get('word_wrap'):
                    sv.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
                else:
                    sv.set_wrap_mode(Gtk.WrapMode.NONE)

                font_desc = Pango.FontDescription()
                font_desc.set_family(settings.get('font_family'))
                font_desc.set_size(settings.get('font_size') * Pango.SCALE)

    def _apply_editor_settings_all(self):
        """Apply editor settings to all open viewers."""
        for tab in self.tabs:
            self._apply_editor_settings(tab['viewer'], tab['file_type'])

    def _on_setting_changed(self, key, value):
        """Called when any setting changes — apply live."""
        if key == 'color_theme':
            self._apply_theme(value)
        elif key == 'tab_layout':
            self._apply_tab_layout(value)
        elif key in ('font_family', 'font_size', 'show_line_numbers',
                     'word_wrap', 'tab_width', 'highlight_current_line',
                     'auto_indent'):
            self._apply_editor_settings_all()

    def _on_prefs_clicked(self, btn):
        """Open the preferences dialog."""
        dialog = PreferencesDialog(self)
        dialog.present()

    def action_preferences(self):
        """Open preferences (for keyboard shortcut)."""
        self._on_prefs_clicked(None)
