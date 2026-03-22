"""
Folio — Markdown Viewer (.md files)
Uses a styled Gtk.TextView for rendered preview and GtkSourceView for raw editing.
No WebKit2 dependency — pure GTK4 rendering.
"""

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('GtkSource', '5')
from gi.repository import Gtk, GtkSource, Pango, Gdk
import re


class MdViewer(Gtk.Box):
    """Markdown viewer/editor with styled preview and raw source editing."""

    def __init__(self, content="", encoding="UTF-8"):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)

        self.encoding = encoding
        self._unsaved = False
        self._raw_content = content

        # Stack to switch between rendered and edit views
        self.stack = Gtk.Stack()
        self.stack.set_vexpand(True)
        self.stack.set_hexpand(True)
        self.stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.stack.set_transition_duration(200)

        # --- Rendered view (styled Gtk.TextView) ---
        self.render_view = Gtk.TextView()
        self.render_view.set_editable(False)
        self.render_view.set_cursor_visible(False)
        self.render_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.render_view.set_top_margin(24)
        self.render_view.set_bottom_margin(24)
        self.render_view.set_left_margin(32)
        self.render_view.set_right_margin(32)
        self.render_view.add_css_class('md-render-view')

        self._setup_render_tags()
        self._render_markdown(content)

        scrolled_render = Gtk.ScrolledWindow()
        scrolled_render.set_vexpand(True)
        scrolled_render.set_hexpand(True)
        scrolled_render.set_child(self.render_view)
        self.stack.add_named(scrolled_render, "view")

        # --- Raw markdown edit view (GtkSourceView) ---
        self.buffer = GtkSource.Buffer()
        self.buffer.set_text(content)

        # Set markdown language
        lm = GtkSource.LanguageManager.get_default()
        lang = lm.get_language('markdown')
        if lang:
            self.buffer.set_language(lang)

        # Dark scheme
        sm = GtkSource.StyleSchemeManager.get_default()
        scheme = sm.get_scheme('Adwaita-dark') or sm.get_scheme('classic-dark')
        if scheme:
            self.buffer.set_style_scheme(scheme)

        self.source_view = GtkSource.View(buffer=self.buffer)
        self.source_view.set_show_line_numbers(True)
        self.source_view.set_monospace(True)
        self.source_view.set_tab_width(4)
        self.source_view.set_auto_indent(True)
        self.source_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.source_view.set_top_margin(8)
        self.source_view.set_bottom_margin(8)
        self.source_view.set_left_margin(8)
        self.source_view.set_right_margin(8)
        self.source_view.set_editable(True)
        self.source_view.set_cursor_visible(True)

        scrolled_edit = Gtk.ScrolledWindow()
        scrolled_edit.set_vexpand(True)
        scrolled_edit.set_hexpand(True)
        scrolled_edit.set_child(self.source_view)
        self.stack.add_named(scrolled_edit, "edit")

        self.append(self.stack)

        # Track changes
        self.buffer.connect('changed', self._on_changed)

        # Start in rendered view
        self.stack.set_visible_child_name("view")

    def _setup_render_tags(self):
        """Create text tags for markdown rendering."""
        buf = self.render_view.get_buffer()
        tag_table = buf.get_tag_table()

        # Headings
        h1 = Gtk.TextTag(name='h1')
        h1.set_property('size-points', 26)
        h1.set_property('weight', Pango.Weight.BOLD)
        h1.set_property('foreground', '#cba6f7')
        h1.set_property('pixels-below-lines', 8)
        h1.set_property('pixels-above-lines', 20)
        tag_table.add(h1)

        h2 = Gtk.TextTag(name='h2')
        h2.set_property('size-points', 22)
        h2.set_property('weight', Pango.Weight.BOLD)
        h2.set_property('foreground', '#cba6f7')
        h2.set_property('pixels-below-lines', 6)
        h2.set_property('pixels-above-lines', 16)
        tag_table.add(h2)

        h3 = Gtk.TextTag(name='h3')
        h3.set_property('size-points', 18)
        h3.set_property('weight', Pango.Weight.BOLD)
        h3.set_property('foreground', '#cba6f7')
        h3.set_property('pixels-below-lines', 4)
        h3.set_property('pixels-above-lines', 14)
        tag_table.add(h3)

        h4 = Gtk.TextTag(name='h4')
        h4.set_property('size-points', 15)
        h4.set_property('weight', Pango.Weight.BOLD)
        h4.set_property('foreground', '#b4befe')
        h4.set_property('pixels-below-lines', 4)
        h4.set_property('pixels-above-lines', 12)
        tag_table.add(h4)

        # Body text
        body = Gtk.TextTag(name='body')
        body.set_property('size-points', 13)
        body.set_property('foreground', '#cdd6f4')
        body.set_property('pixels-below-lines', 4)
        tag_table.add(body)

        # Bold
        bold = Gtk.TextTag(name='bold')
        bold.set_property('weight', Pango.Weight.BOLD)
        tag_table.add(bold)

        # Italic
        italic = Gtk.TextTag(name='italic')
        italic.set_property('style', Pango.Style.ITALIC)
        tag_table.add(italic)

        # Bold italic
        bold_italic = Gtk.TextTag(name='bold_italic')
        bold_italic.set_property('weight', Pango.Weight.BOLD)
        bold_italic.set_property('style', Pango.Style.ITALIC)
        tag_table.add(bold_italic)

        # Inline code
        code = Gtk.TextTag(name='code')
        code.set_property('family', 'monospace')
        code.set_property('foreground', '#a6e3a1')
        code.set_property('background', '#313244')
        tag_table.add(code)

        # Code block
        code_block = Gtk.TextTag(name='code_block')
        code_block.set_property('family', 'monospace')
        code_block.set_property('size-points', 12)
        code_block.set_property('foreground', '#a6e3a1')
        code_block.set_property('background', '#181825')
        code_block.set_property('left-margin', 48)
        code_block.set_property('pixels-above-lines', 2)
        code_block.set_property('pixels-below-lines', 2)
        tag_table.add(code_block)

        # Blockquote
        quote = Gtk.TextTag(name='quote')
        quote.set_property('foreground', '#a6adc8')
        quote.set_property('style', Pango.Style.ITALIC)
        quote.set_property('left-margin', 48)
        quote.set_property('pixels-above-lines', 4)
        quote.set_property('pixels-below-lines', 4)
        tag_table.add(quote)

        # List bullet/marker
        list_item = Gtk.TextTag(name='list_item')
        list_item.set_property('size-points', 13)
        list_item.set_property('foreground', '#cdd6f4')
        list_item.set_property('left-margin', 48)
        list_item.set_property('pixels-below-lines', 2)
        tag_table.add(list_item)

        # Bullet marker colour
        bullet = Gtk.TextTag(name='bullet')
        bullet.set_property('foreground', '#89b4fa')
        bullet.set_property('weight', Pango.Weight.BOLD)
        tag_table.add(bullet)

        # Horizontal rule
        hr = Gtk.TextTag(name='hr')
        hr.set_property('foreground', '#45475a')
        hr.set_property('size-points', 6)
        hr.set_property('pixels-above-lines', 12)
        hr.set_property('pixels-below-lines', 12)
        tag_table.add(hr)

        # Link
        link = Gtk.TextTag(name='link')
        link.set_property('foreground', '#89b4fa')
        link.set_property('underline', Pango.Underline.SINGLE)
        tag_table.add(link)

        # Strikethrough
        strike = Gtk.TextTag(name='strike')
        strike.set_property('strikethrough', True)
        tag_table.add(strike)

    def _render_markdown(self, text):
        """Parse markdown and insert styled text into the render view."""
        buf = self.render_view.get_buffer()
        buf.set_text("")

        lines = text.split('\n')
        i = 0
        in_code_block = False
        code_block_lines = []

        while i < len(lines):
            line = lines[i]

            # Fenced code blocks
            if line.strip().startswith('```'):
                if in_code_block:
                    # End code block
                    code_text = '\n'.join(code_block_lines)
                    self._insert_text(buf, code_text + '\n', ['code_block'])
                    code_block_lines = []
                    in_code_block = False
                else:
                    in_code_block = True
                    code_block_lines = []
                i += 1
                continue

            if in_code_block:
                code_block_lines.append(line)
                i += 1
                continue

            # Blank line
            if not line.strip():
                self._insert_text(buf, '\n', ['body'])
                i += 1
                continue

            # Headings
            heading_match = re.match(r'^(#{1,6})\s+(.*)', line)
            if heading_match:
                level = len(heading_match.group(1))
                text_content = heading_match.group(2).strip()
                tag_name = f'h{min(level, 4)}'
                self._insert_rich_line(buf, text_content, tag_name)
                i += 1
                continue

            # Horizontal rule
            if re.match(r'^(\*{3,}|-{3,}|_{3,})\s*$', line.strip()):
                self._insert_text(buf, '─' * 60 + '\n', ['hr'])
                i += 1
                continue

            # Blockquote
            if line.strip().startswith('>'):
                quote_text = re.sub(r'^>\s*', '', line.strip())
                self._insert_rich_line(buf, quote_text, 'quote')
                i += 1
                continue

            # Unordered list
            list_match = re.match(r'^(\s*)([-*+])\s+(.*)', line)
            if list_match:
                indent = len(list_match.group(1))
                content = list_match.group(3)
                indent_str = '  ' * (indent // 2)
                self._insert_text(buf, f'{indent_str}  • ', ['bullet', 'list_item'])
                self._insert_inline_markup(buf, content, 'list_item')
                self._insert_text(buf, '\n', ['list_item'])
                i += 1
                continue

            # Ordered list
            ordered_match = re.match(r'^(\s*)(\d+)[.)]\s+(.*)', line)
            if ordered_match:
                indent = len(ordered_match.group(1))
                number = ordered_match.group(2)
                content = ordered_match.group(3)
                indent_str = '  ' * (indent // 2)
                self._insert_text(buf, f'{indent_str}  {number}. ', ['bullet', 'list_item'])
                self._insert_inline_markup(buf, content, 'list_item')
                self._insert_text(buf, '\n', ['list_item'])
                i += 1
                continue

            # Normal paragraph
            self._insert_rich_line(buf, line, 'body')
            i += 1

        # Close any unclosed code block
        if in_code_block and code_block_lines:
            code_text = '\n'.join(code_block_lines)
            self._insert_text(buf, code_text + '\n', ['code_block'])

    def _insert_text(self, buf, text, tag_names):
        """Insert text with one or more tags applied."""
        end = buf.get_end_iter()
        start_offset = end.get_offset()
        buf.insert(end, text)
        start_iter = buf.get_iter_at_offset(start_offset)
        end_iter = buf.get_end_iter()
        for tag_name in tag_names:
            buf.apply_tag_by_name(tag_name, start_iter, end_iter)

    def _insert_rich_line(self, buf, text, base_tag):
        """Insert a line with inline markdown formatting (bold, italic, code, links)."""
        self._insert_inline_markup(buf, text, base_tag)
        self._insert_text(buf, '\n', [base_tag])

    def _insert_inline_markup(self, buf, text, base_tag):
        """Parse inline markdown (bold, italic, code, strikethrough) and insert styled."""
        # Pattern for inline elements: ***bold italic***, **bold**, *italic*,
        # `code`, ~~strike~~, [link](url)
        pattern = re.compile(
            r'(\*\*\*(.+?)\*\*\*)'       # bold italic
            r'|(\*\*(.+?)\*\*)'           # bold
            r'|(\*(.+?)\*)'               # italic
            r'|(`(.+?)`)'                 # inline code
            r'|(~~(.+?)~~)'               # strikethrough
            r'|(\[([^\]]+)\]\([^)]+\))'   # link [text](url)
        )

        last_end = 0
        for m in pattern.finditer(text):
            # Insert text before this match
            if m.start() > last_end:
                self._insert_text(buf, text[last_end:m.start()], [base_tag])

            if m.group(2):  # bold italic
                self._insert_text(buf, m.group(2), [base_tag, 'bold_italic'])
            elif m.group(4):  # bold
                self._insert_text(buf, m.group(4), [base_tag, 'bold'])
            elif m.group(6):  # italic
                self._insert_text(buf, m.group(6), [base_tag, 'italic'])
            elif m.group(8):  # code
                self._insert_text(buf, m.group(8), ['code'])
            elif m.group(10):  # strikethrough
                self._insert_text(buf, m.group(10), [base_tag, 'strike'])
            elif m.group(11):  # link
                link_text = m.group(12)
                self._insert_text(buf, link_text, [base_tag, 'link'])

            last_end = m.end()

        # Insert remaining text
        if last_end < len(text):
            self._insert_text(buf, text[last_end:], [base_tag])

    def _on_changed(self, buffer):
        if self.source_view.get_editable():
            self._unsaved = True

    def set_editing(self, enabled):
        """Toggle between rendered view and raw edit mode."""
        if enabled:
            self.stack.set_visible_child_name("edit")
        else:
            # Re-render from buffer content
            self._raw_content = self.get_raw_content()
            self._render_markdown(self._raw_content)
            self.stack.set_visible_child_name("view")

    def is_editing(self):
        return self.stack.get_visible_child_name() == "edit"

    def get_raw_content(self):
        """Return current raw markdown text."""
        start = self.buffer.get_start_iter()
        end = self.buffer.get_end_iter()
        return self.buffer.get_text(start, end, True)

    def get_content(self):
        return self.get_raw_content()

    def get_cursor_position(self):
        """Return (line, column) tuple when in edit mode."""
        if not self.is_editing():
            return None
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
        return "md"
