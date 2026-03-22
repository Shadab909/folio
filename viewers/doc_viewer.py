"""
Folio — DOCX Viewer (.docx / .doc files)
Uses python-docx for reading with rich styled display in Gtk.TextView,
featuring colors, alignment, font sizing, and formatting that resembles
a word processor.
GtkSourceView for plain-text editing.
Legacy .doc files are auto-converted to .docx via LibreOffice.
Saves preserve original formatting by updating the docx in-place.
"""

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('GtkSource', '5')
from gi.repository import Gtk, GtkSource, Pango, Gdk

from docx import Document as DocxDocument
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
import os
import subprocess
import tempfile


class DocViewer(Gtk.Box):
    """DOCX viewer/editor with richly styled read-only view and plain-text edit mode."""

    def __init__(self, file_path, encoding="UTF-8"):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)

        self.file_path = file_path
        self.encoding = encoding
        self._unsaved = False
        self._paragraphs_data = []
        self._tag_counter = 0  # unique tag names
        self._doc = None  # Keep the original Document object for save
        self._docx_path = file_path  # Actual .docx path (may differ for .doc)
        self._is_converted_doc = False  # True if original was .doc

        # Handle legacy .doc → convert to .docx via LibreOffice
        ext = os.path.splitext(file_path)[1].lower()
        if ext == '.doc':
            self._docx_path = self._convert_doc_to_docx(file_path)
            self._is_converted_doc = True

        # Read document
        self._plain_text = ""
        try:
            self._doc = DocxDocument(self._docx_path)
            self._paragraphs_data = self._extract_paragraphs(self._doc)
            self._plain_text = "\n".join(p['text'] for p in self._paragraphs_data)
        except Exception as e:
            self._plain_text = f"Error loading document: {e}"
            self._paragraphs_data = [{'text': self._plain_text, 'style': 'Normal',
                                       'alignment': None, 'runs': []}]

        # Stack to switch views
        self.stack = Gtk.Stack()
        self.stack.set_vexpand(True)
        self.stack.set_hexpand(True)
        self.stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.stack.set_transition_duration(200)

        # --- Styled read-only view (Gtk.TextView) ---
        self.styled_view = Gtk.TextView()
        self.styled_view.set_editable(False)
        self.styled_view.set_cursor_visible(False)
        self.styled_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.styled_view.set_top_margin(28)
        self.styled_view.set_bottom_margin(28)
        self.styled_view.set_left_margin(40)
        self.styled_view.set_right_margin(40)
        self.styled_view.add_css_class('doc-styled-view')

        self._apply_styled_content()

        scrolled_styled = Gtk.ScrolledWindow()
        scrolled_styled.set_vexpand(True)
        scrolled_styled.set_hexpand(True)
        scrolled_styled.set_child(self.styled_view)
        self.stack.add_named(scrolled_styled, "view")

        # --- Plain-text edit view (GtkSourceView) ---
        self.buffer = GtkSource.Buffer()
        self.buffer.set_text(self._plain_text)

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

        # Start in read-only view
        self.stack.set_visible_child_name("view")

    def _convert_doc_to_docx(self, doc_path):
        """Convert a legacy .doc file to .docx using LibreOffice CLI.
        Returns path to the converted .docx file."""
        try:
            tmp_dir = tempfile.mkdtemp(prefix="folio_doc_")
            subprocess.run(
                ['libreoffice', '--headless', '--convert-to', 'docx', doc_path,
                 '--outdir', tmp_dir],
                capture_output=True, timeout=30, check=True,
            )
            basename = os.path.splitext(os.path.basename(doc_path))[0] + '.docx'
            converted = os.path.join(tmp_dir, basename)
            if os.path.exists(converted):
                return converted
            # fallback — return original path (will error in DocxDocument)
            return doc_path
        except Exception as e:
            print(f"Error converting .doc to .docx: {e}")
            return doc_path

    def _extract_paragraphs(self, doc):
        """Extract paragraph data from docx document with full formatting info."""
        paragraphs = []
        for para in doc.paragraphs:
            style_name = para.style.name if para.style else 'Normal'

            # Alignment
            alignment = None
            if para.alignment is not None:
                alignment = para.alignment

            # Paragraph-level formatting from style
            para_font_size = None
            para_font_color = None
            if para.style and para.style.font:
                if para.style.font.size:
                    para_font_size = para.style.font.size
                if para.style.font.color and para.style.font.color.rgb:
                    para_font_color = str(para.style.font.color.rgb)

            runs = []
            for run in para.runs:
                font_color = None
                if run.font.color and run.font.color.rgb:
                    font_color = str(run.font.color.rgb)
                elif para_font_color:
                    font_color = para_font_color

                font_size = None
                if run.font.size:
                    font_size = run.font.size
                elif para_font_size:
                    font_size = para_font_size

                font_name = None
                if run.font.name:
                    font_name = run.font.name

                runs.append({
                    'text': run.text,
                    'bold': run.bold,
                    'italic': run.italic,
                    'underline': run.underline,
                    'font_size': font_size,
                    'font_color': font_color,
                    'font_name': font_name,
                })

            paragraphs.append({
                'text': para.text,
                'style': style_name,
                'alignment': alignment,
                'runs': runs,
            })
        return paragraphs

    def _next_tag_name(self, prefix="run"):
        """Generate a unique tag name."""
        self._tag_counter += 1
        return f"{prefix}_{self._tag_counter}"

    def _apply_styled_content(self):
        """Apply richly styled paragraphs to the Gtk.TextView."""
        buf = self.styled_view.get_buffer()
        tag_table = buf.get_tag_table()

        # Pre-define heading templates
        heading_styles = {
            'Title':     {'size': 28, 'weight': Pango.Weight.BOLD,  'color': '#89b4fa',
                           'above': 8, 'below': 16},
            'Heading 1': {'size': 26, 'weight': Pango.Weight.BOLD,  'color': '#cba6f7',
                           'above': 20, 'below': 10},
            'Heading 2': {'size': 22, 'weight': Pango.Weight.BOLD,  'color': '#89b4fa',
                           'above': 16, 'below': 8},
            'Heading 3': {'size': 18, 'weight': Pango.Weight.SEMIBOLD, 'color': '#a6e3a1',
                           'above': 14, 'below': 6},
            'Heading 4': {'size': 15, 'weight': Pango.Weight.SEMIBOLD, 'color': '#f9e2af',
                           'above': 12, 'below': 4},
        }

        for i, para in enumerate(self._paragraphs_data):
            if i > 0:
                end_iter = buf.get_end_iter()
                buf.insert(end_iter, "\n")

            style = para['style']
            alignment = para['alignment']

            # Determine if this is a heading
            heading_cfg = None
            for key, cfg in heading_styles.items():
                if key in style or style == key:
                    heading_cfg = cfg
                    break

            if para['runs']:
                for run in para['runs']:
                    if not run['text']:
                        continue

                    end_iter = buf.get_end_iter()
                    start_offset = end_iter.get_offset()
                    buf.insert(end_iter, run['text'])
                    start_iter = buf.get_iter_at_offset(start_offset)
                    end_iter = buf.get_end_iter()

                    # Create a unique tag for this run
                    tag_name = self._next_tag_name()
                    tag = Gtk.TextTag(name=tag_name)

                    # Size
                    if heading_cfg:
                        tag.set_property('size-points', heading_cfg['size'])
                        tag.set_property('weight', heading_cfg['weight'])
                        tag.set_property('foreground', heading_cfg['color'])
                        tag.set_property('pixels-above-lines', heading_cfg['above'])
                        tag.set_property('pixels-below-lines', heading_cfg['below'])
                    else:
                        # Normal paragraph
                        if run['font_size']:
                            pt_size = run['font_size'] / 12700  # EMU to points
                            tag.set_property('size-points', max(pt_size, 8))
                        else:
                            tag.set_property('size-points', 12)
                        tag.set_property('pixels-below-lines', 3)
                        tag.set_property('pixels-above-lines', 2)

                    # Color
                    if not heading_cfg and run['font_color']:
                        try:
                            r = int(run['font_color'][0:2], 16)
                            g = int(run['font_color'][2:4], 16)
                            b = int(run['font_color'][4:6], 16)
                            # Brighten dark colors for dark theme visibility
                            brightness = (r * 299 + g * 587 + b * 114) / 1000
                            if brightness < 80:
                                # Too dark for dark bg -> use light text color
                                tag.set_property('foreground', '#cdd6f4')
                            else:
                                tag.set_property('foreground', f'#{run["font_color"]}')
                        except (ValueError, IndexError):
                            tag.set_property('foreground', '#cdd6f4')
                    elif not heading_cfg:
                        tag.set_property('foreground', '#cdd6f4')

                    # Font family
                    if run['font_name']:
                        tag.set_property('family', run['font_name'])

                    # Bold / Italic / Underline
                    if run['bold']:
                        tag.set_property('weight', Pango.Weight.BOLD)
                    if run['italic']:
                        tag.set_property('style', Pango.Style.ITALIC)
                    if run['underline']:
                        tag.set_property('underline', Pango.Underline.SINGLE)

                    # Alignment
                    if alignment is not None:
                        try:
                            if alignment == WD_ALIGN_PARAGRAPH.CENTER:
                                tag.set_property('justification', Gtk.Justification.CENTER)
                            elif alignment == WD_ALIGN_PARAGRAPH.RIGHT:
                                tag.set_property('justification', Gtk.Justification.RIGHT)
                            elif alignment == WD_ALIGN_PARAGRAPH.JUSTIFY:
                                tag.set_property('justification', Gtk.Justification.FILL)
                            else:
                                tag.set_property('justification', Gtk.Justification.LEFT)
                        except Exception:
                            pass

                    tag_table.add(tag)
                    buf.apply_tag_by_name(tag_name, start_iter, end_iter)

            else:
                # No runs — just plain text
                if not para['text']:
                    continue

                end_iter = buf.get_end_iter()
                start_offset = end_iter.get_offset()
                buf.insert(end_iter, para['text'])
                start_iter = buf.get_iter_at_offset(start_offset)
                end_iter = buf.get_end_iter()

                tag_name = self._next_tag_name()
                tag = Gtk.TextTag(name=tag_name)

                if heading_cfg:
                    tag.set_property('size-points', heading_cfg['size'])
                    tag.set_property('weight', heading_cfg['weight'])
                    tag.set_property('foreground', heading_cfg['color'])
                    tag.set_property('pixels-above-lines', heading_cfg['above'])
                    tag.set_property('pixels-below-lines', heading_cfg['below'])
                else:
                    tag.set_property('size-points', 12)
                    tag.set_property('foreground', '#cdd6f4')
                    tag.set_property('pixels-below-lines', 3)
                    tag.set_property('pixels-above-lines', 2)

                if alignment is not None:
                    try:
                        if alignment == WD_ALIGN_PARAGRAPH.CENTER:
                            tag.set_property('justification', Gtk.Justification.CENTER)
                        elif alignment == WD_ALIGN_PARAGRAPH.RIGHT:
                            tag.set_property('justification', Gtk.Justification.RIGHT)
                        elif alignment == WD_ALIGN_PARAGRAPH.JUSTIFY:
                            tag.set_property('justification', Gtk.Justification.FILL)
                        else:
                            tag.set_property('justification', Gtk.Justification.LEFT)
                    except Exception:
                        pass

                tag_table.add(tag)
                buf.apply_tag_by_name(tag_name, start_iter, end_iter)

    def save_docx(self, path=None):
        """Save edits back into the .docx, preserving original formatting.

        Updates each paragraph's run text in-place within the original
        Document object so bold/italic/color/alignment are kept.
        """
        if not self._doc:
            return False

        save_path = path or self._docx_path

        # Get edited lines from the source buffer
        start_iter = self.buffer.get_start_iter()
        end_iter = self.buffer.get_end_iter()
        edited_text = self.buffer.get_text(start_iter, end_iter, True)
        edited_lines = edited_text.split('\n')

        doc_paras = self._doc.paragraphs

        for i, para in enumerate(doc_paras):
            if i < len(edited_lines):
                new_text = edited_lines[i]
            else:
                new_text = ""

            if para.runs:
                # Distribute edited text across existing runs to preserve formatting.
                # Strategy: put all new text into the first run, clear the rest.
                # This preserves the first run's formatting for the entire paragraph.
                old_full = para.text
                if new_text != old_full:
                    para.runs[0].text = new_text
                    for run in para.runs[1:]:
                        run.text = ""
            else:
                # No runs — update the paragraph text directly
                # Clear existing content and add a run
                if para.text != new_text:
                    para.clear()
                    para.add_run(new_text)

        # Handle extra lines added by the user (beyond original paragraph count)
        for i in range(len(doc_paras), len(edited_lines)):
            line = edited_lines[i]
            if line:  # Only add non-empty extra paragraphs
                new_para = self._doc.add_paragraph(line)

        try:
            # Ensure save path ends with .docx
            if not save_path.endswith('.docx'):
                save_path = save_path.rsplit('.', 1)[0] + '.docx'
            self._doc.save(save_path)
            self._docx_path = save_path
            return True
        except Exception as e:
            print(f"Error saving docx: {e}")
            return False

    def _on_changed(self, buffer):
        if self.source_view.get_editable():
            self._unsaved = True

    def set_editing(self, enabled):
        """Toggle between styled view and plain-text edit mode."""
        if enabled:
            self.stack.set_visible_child_name("edit")
        else:
            # Re-render styled view from edited content
            self._re_render_styled_view()
            self.stack.set_visible_child_name("view")

    def _re_render_styled_view(self):
        """Re-render the styled read-only view from the current edit buffer,
        updating the original document's paragraph data."""
        start_iter = self.buffer.get_start_iter()
        end_iter = self.buffer.get_end_iter()
        edited_text = self.buffer.get_text(start_iter, end_iter, True)
        edited_lines = edited_text.split('\n')

        # Update paragraphs data to match edited text
        for i, para in enumerate(self._paragraphs_data):
            if i < len(edited_lines):
                para['text'] = edited_lines[i]
                # Update run texts too
                if para['runs']:
                    para['runs'][0]['text'] = edited_lines[i]
                    for run in para['runs'][1:]:
                        run['text'] = ''
            else:
                para['text'] = ''
                if para['runs']:
                    for run in para['runs']:
                        run['text'] = ''

        # Add new paragraphs for extra lines
        for i in range(len(self._paragraphs_data), len(edited_lines)):
            if edited_lines[i]:
                self._paragraphs_data.append({
                    'text': edited_lines[i],
                    'style': 'Normal',
                    'alignment': None,
                    'runs': [{'text': edited_lines[i], 'bold': None, 'italic': None,
                              'underline': None, 'font_size': None, 'font_color': None,
                              'font_name': None}],
                })

        # Clear and re-apply styled content
        buf = self.styled_view.get_buffer()
        buf.set_text("")
        # Reset tag counter to avoid tag name collisions
        self._tag_counter = 0
        # Clear existing tags
        tag_table = buf.get_tag_table()
        tags_to_remove = []
        tag_table.foreach(lambda tag, data: tags_to_remove.append(tag), None)
        for tag in tags_to_remove:
            tag_table.remove(tag)
        self._apply_styled_content()

    def is_editing(self):
        return self.stack.get_visible_child_name() == "edit"

    def get_content(self):
        """Return current plain-text content."""
        start = self.buffer.get_start_iter()
        end = self.buffer.get_end_iter()
        return self.buffer.get_text(start, end, True)

    def get_cursor_position(self):
        """Return (line, column) when in edit mode."""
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
        return "docx"
