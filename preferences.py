"""
Folio — Preferences Dialog
Settings window with Appearance and Editor sections.
"""

import gi
gi.require_version('Gtk', '4.0')
from gi.repository import Gtk, Pango

import settings


class PreferencesDialog(Gtk.Window):
    """Preferences window for Folio."""

    def __init__(self, parent):
        super().__init__(
            title="Preferences",
            transient_for=parent,
            modal=True,
            default_width=480,
            default_height=520,
            resizable=False,
        )
        self.add_css_class('preferences-dialog')

        # Main box
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(main_box)

        # Header
        header = Gtk.HeaderBar()
        header.set_show_title_buttons(True)
        self.set_titlebar(header)

        # Scrollable content
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_vexpand(True)
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        main_box.append(scrolled)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        content.set_margin_top(16)
        content.set_margin_bottom(16)
        content.set_margin_start(24)
        content.set_margin_end(24)
        scrolled.set_child(content)

        # ── Appearance Section ──
        content.append(self._section_header("Appearance"))

        # Color Theme
        theme_row = self._setting_row("Color Theme")
        self.theme_dropdown = Gtk.DropDown()
        theme_ids = list(settings.THEMES.keys())
        theme_labels = list(settings.THEMES.values())
        string_list = Gtk.StringList()
        for label in theme_labels:
            string_list.append(label)
        self.theme_dropdown.set_model(string_list)

        current_theme = settings.get('color_theme')
        if current_theme in theme_ids:
            self.theme_dropdown.set_selected(theme_ids.index(current_theme))
        self._theme_ids = theme_ids
        self.theme_dropdown.connect('notify::selected', self._on_theme_changed)
        theme_row.append(self.theme_dropdown)
        content.append(theme_row)

        # Tab Layout
        tab_row = self._setting_row("Tab Layout")
        self.tab_layout_dropdown = Gtk.DropDown()
        tab_list = Gtk.StringList()
        tab_list.append("Horizontal (scrollable)")
        tab_list.append("Wrapped (multi-row)")
        self.tab_layout_dropdown.set_model(tab_list)
        current_layout = settings.get('tab_layout')
        self.tab_layout_dropdown.set_selected(0 if current_layout == 'horizontal' else 1)
        self.tab_layout_dropdown.connect('notify::selected', self._on_tab_layout_changed)
        tab_row.append(self.tab_layout_dropdown)
        content.append(tab_row)

        content.append(self._separator())

        # ── Editor Section ──
        content.append(self._section_header("Editor"))

        # Font Family
        font_row = self._setting_row("Font Family")
        self.font_entry = Gtk.Entry()
        self.font_entry.set_text(settings.get('font_family'))
        self.font_entry.set_width_chars(18)
        self.font_entry.connect('activate', self._on_font_changed)
        focus_ctrl = Gtk.EventControllerFocus()
        focus_ctrl.connect('leave', lambda c: self._on_font_changed(self.font_entry))
        self.font_entry.add_controller(focus_ctrl)
        font_row.append(self.font_entry)
        content.append(font_row)

        # Font Size
        size_row = self._setting_row("Font Size")
        self.font_size_spin = Gtk.SpinButton()
        adjustment = Gtk.Adjustment(
            value=settings.get('font_size'),
            lower=8, upper=36, step_increment=1,
        )
        self.font_size_spin.set_adjustment(adjustment)
        self.font_size_spin.connect('value-changed', self._on_font_size_changed)
        size_row.append(self.font_size_spin)
        content.append(size_row)

        # Tab Width
        tw_row = self._setting_row("Tab Width")
        self.tab_width_spin = Gtk.SpinButton()
        tw_adj = Gtk.Adjustment(
            value=settings.get('tab_width'),
            lower=2, upper=8, step_increment=1,
        )
        self.tab_width_spin.set_adjustment(tw_adj)
        self.tab_width_spin.connect('value-changed', self._on_tab_width_changed)
        tw_row.append(self.tab_width_spin)
        content.append(tw_row)

        content.append(self._separator())

        # ── Toggles Section ──
        content.append(self._section_header("Display"))

        # Line Numbers
        ln_row = self._setting_row("Show Line Numbers")
        self.line_numbers_switch = Gtk.Switch()
        self.line_numbers_switch.set_active(settings.get('show_line_numbers'))
        self.line_numbers_switch.set_valign(Gtk.Align.CENTER)
        self.line_numbers_switch.connect('notify::active', self._on_line_numbers_changed)
        ln_row.append(self.line_numbers_switch)
        content.append(ln_row)

        # Word Wrap
        ww_row = self._setting_row("Word Wrap")
        self.word_wrap_switch = Gtk.Switch()
        self.word_wrap_switch.set_active(settings.get('word_wrap'))
        self.word_wrap_switch.set_valign(Gtk.Align.CENTER)
        self.word_wrap_switch.connect('notify::active', self._on_word_wrap_changed)
        ww_row.append(self.word_wrap_switch)
        content.append(ww_row)

        # Highlight Current Line
        hl_row = self._setting_row("Highlight Current Line")
        self.highlight_switch = Gtk.Switch()
        self.highlight_switch.set_active(settings.get('highlight_current_line'))
        self.highlight_switch.set_valign(Gtk.Align.CENTER)
        self.highlight_switch.connect('notify::active', self._on_highlight_changed)
        hl_row.append(self.highlight_switch)
        content.append(hl_row)

        # Auto-Indent
        ai_row = self._setting_row("Auto-Indent")
        self.auto_indent_switch = Gtk.Switch()
        self.auto_indent_switch.set_active(settings.get('auto_indent'))
        self.auto_indent_switch.set_valign(Gtk.Align.CENTER)
        self.auto_indent_switch.connect('notify::active', self._on_auto_indent_changed)
        ai_row.append(self.auto_indent_switch)
        content.append(ai_row)

    # ── Helpers ──

    def _section_header(self, text):
        label = Gtk.Label(label=text)
        label.add_css_class('prefs-section-header')
        label.set_halign(Gtk.Align.START)
        label.set_margin_top(12)
        label.set_margin_bottom(8)
        return label

    def _setting_row(self, label_text):
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        row.add_css_class('prefs-row')
        row.set_margin_top(4)
        row.set_margin_bottom(4)
        label = Gtk.Label(label=label_text)
        label.add_css_class('prefs-label')
        label.set_halign(Gtk.Align.START)
        label.set_hexpand(True)
        row.append(label)
        return row

    def _separator(self):
        sep = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        sep.set_margin_top(12)
        sep.set_margin_bottom(4)
        return sep

    # ── Callbacks ──

    def _on_theme_changed(self, dropdown, pspec):
        idx = dropdown.get_selected()
        if 0 <= idx < len(self._theme_ids):
            settings.set_value('color_theme', self._theme_ids[idx])

    def _on_tab_layout_changed(self, dropdown, pspec):
        idx = dropdown.get_selected()
        settings.set_value('tab_layout', 'horizontal' if idx == 0 else 'wrapped')

    def _on_font_changed(self, entry):
        val = self.font_entry.get_text().strip()
        if val:
            settings.set_value('font_family', val)

    def _on_font_size_changed(self, spin):
        settings.set_value('font_size', int(spin.get_value()))

    def _on_tab_width_changed(self, spin):
        settings.set_value('tab_width', int(spin.get_value()))

    def _on_line_numbers_changed(self, switch, pspec):
        settings.set_value('show_line_numbers', switch.get_active())

    def _on_word_wrap_changed(self, switch, pspec):
        settings.set_value('word_wrap', switch.get_active())

    def _on_highlight_changed(self, switch, pspec):
        settings.set_value('highlight_current_line', switch.get_active())

    def _on_auto_indent_changed(self, switch, pspec):
        settings.set_value('auto_indent', switch.get_active())
