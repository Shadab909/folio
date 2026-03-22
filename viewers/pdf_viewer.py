"""
Folio — PDF Viewer (.pdf files)
Uses Poppler + Cairo to render PDF pages in a scrollable viewer.
Supports zoom controls and vertical scrolling through all pages.
Always read-only.
"""

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Poppler', '0.18')
from gi.repository import Gtk, Poppler, Gio
import cairo
import math


class PdfViewer(Gtk.Box):
    """PDF viewer widget using Poppler and Cairo with scroll + zoom."""

    ZOOM_LEVELS = [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0]
    DEFAULT_ZOOM_INDEX = 2  # 1.0x

    def __init__(self, file_path):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)

        self.file_path = file_path
        self.document = None
        self.current_page = 0
        self.total_pages = 0
        self._zoom_index = self.DEFAULT_ZOOM_INDEX
        self._page_gap = 16  # px between pages

        # Load document
        gfile = Gio.File.new_for_path(file_path)
        uri = gfile.get_uri()
        try:
            self.document = Poppler.Document.new_from_file(uri, None)
            self.total_pages = self.document.get_n_pages()
        except Exception as e:
            print(f"Error loading PDF: {e}")

        # Cache page sizes
        self._page_sizes = []
        if self.document:
            for i in range(self.total_pages):
                page = self.document.get_page(i)
                if page:
                    self._page_sizes.append(page.get_size())
                else:
                    self._page_sizes.append((612, 792))  # default US Letter

        # Drawing area for all pages
        self.drawing_area = Gtk.DrawingArea()
        self.drawing_area.set_hexpand(True)
        self.drawing_area.set_draw_func(self._draw_all_pages)
        self._update_drawing_area_size()

        # Scrolled window for vertical scrolling
        self.scrolled = Gtk.ScrolledWindow()
        self.scrolled.set_vexpand(True)
        self.scrolled.set_hexpand(True)
        self.scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        self.scrolled.set_child(self.drawing_area)
        self.append(self.scrolled)

        # Redraw when scrolling so newly-visible pages are rendered
        self.scrolled.get_vadjustment().connect('value-changed', self._on_scroll)

        # Bottom bar: nav + zoom controls
        bottom_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        bottom_bar.set_halign(Gtk.Align.CENTER)
        bottom_bar.set_margin_top(6)
        bottom_bar.set_margin_bottom(6)
        bottom_bar.add_css_class('pdf-nav')

        # Page navigation
        self.prev_btn = Gtk.Button(label="← prev")
        self.prev_btn.connect('clicked', self._on_prev)
        self.prev_btn.add_css_class('flat')
        bottom_bar.append(self.prev_btn)

        self.page_label = Gtk.Label()
        self.page_label.add_css_class('pdf-page-label')
        bottom_bar.append(self.page_label)

        self.next_btn = Gtk.Button(label="next →")
        self.next_btn.connect('clicked', self._on_next)
        self.next_btn.add_css_class('flat')
        bottom_bar.append(self.next_btn)

        # Separator
        sep = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
        sep.set_margin_start(12)
        sep.set_margin_end(12)
        bottom_bar.append(sep)

        # Zoom controls
        zoom_out_btn = Gtk.Button(label="−")
        zoom_out_btn.connect('clicked', self._on_zoom_out)
        zoom_out_btn.add_css_class('flat')
        zoom_out_btn.set_tooltip_text("Zoom out")
        bottom_bar.append(zoom_out_btn)

        self.zoom_label = Gtk.Label()
        self.zoom_label.add_css_class('pdf-page-label')
        bottom_bar.append(self.zoom_label)

        zoom_in_btn = Gtk.Button(label="+")
        zoom_in_btn.connect('clicked', self._on_zoom_in)
        zoom_in_btn.add_css_class('flat')
        zoom_in_btn.set_tooltip_text("Zoom in")
        bottom_bar.append(zoom_in_btn)

        # Fit width button
        fit_btn = Gtk.Button(label="Fit")
        fit_btn.connect('clicked', self._on_fit_width)
        fit_btn.add_css_class('flat')
        fit_btn.set_tooltip_text("Fit to width")
        bottom_bar.append(fit_btn)

        self.append(bottom_bar)
        self._update_nav()

    @property
    def zoom(self):
        return self.ZOOM_LEVELS[self._zoom_index]

    def _update_drawing_area_size(self):
        """Set drawing area size to fit all pages at current zoom."""
        if not self._page_sizes:
            return
        total_height = 0
        max_width = 0
        for pw, ph in self._page_sizes:
            w = pw * self.zoom
            h = ph * self.zoom
            total_height += h + self._page_gap
            max_width = max(max_width, w)

        total_height += self._page_gap  # top padding
        padding = 40
        self.drawing_area.set_content_width(int(max_width + padding * 2))
        self.drawing_area.set_content_height(int(total_height))

    def _draw_all_pages(self, area, cr, width, height, data=None):
        """Render only PDF pages visible in the current scroll viewport."""
        if not self.document or self.total_pages == 0:
            cr.set_source_rgb(0.8, 0.2, 0.2)
            cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
            cr.set_font_size(14)
            cr.move_to(20, 40)
            cr.show_text("Unable to load PDF")
            return

        # Determine the visible vertical range from the scroll adjustment
        vadj = self.scrolled.get_vadjustment()
        if vadj:
            vis_top = vadj.get_value()
            vis_bottom = vis_top + vadj.get_page_size()
        else:
            vis_top = 0
            vis_bottom = height

        y_offset = self._page_gap

        for i in range(self.total_pages):
            page_width, page_height = self._page_sizes[i]
            scaled_w = page_width * self.zoom
            scaled_h = page_height * self.zoom

            page_bottom = y_offset + scaled_h

            # Skip pages completely above the viewport
            if page_bottom < vis_top - 100:
                y_offset = page_bottom + self._page_gap
                continue

            # Stop once we're completely below the viewport
            if y_offset > vis_bottom + 100:
                break

            page = self.document.get_page(i)
            if not page:
                y_offset = page_bottom + self._page_gap
                continue

            # Center page horizontally
            x_offset = (width - scaled_w) / 2
            if x_offset < 20:
                x_offset = 20

            # Draw page shadow
            cr.set_source_rgba(0, 0, 0, 0.25)
            cr.rectangle(x_offset + 3, y_offset + 3, scaled_w, scaled_h)
            cr.fill()

            # Draw white page background
            cr.set_source_rgb(1, 1, 1)
            cr.rectangle(x_offset, y_offset, scaled_w, scaled_h)
            cr.fill()

            # Render PDF page
            cr.save()
            cr.translate(x_offset, y_offset)
            cr.scale(self.zoom, self.zoom)
            page.render(cr)
            cr.restore()

            y_offset = page_bottom + self._page_gap

    def _scroll_to_page(self, page_index):
        """Scroll to a specific page."""
        y_offset = self._page_gap
        for i in range(page_index):
            _, ph = self._page_sizes[i]
            y_offset += ph * self.zoom + self._page_gap

        vadj = self.scrolled.get_vadjustment()
        if vadj:
            vadj.set_value(y_offset - 10)

    def _on_prev(self, btn):
        if self.current_page > 0:
            self.current_page -= 1
            self._update_nav()
            self._scroll_to_page(self.current_page)

    def _on_next(self, btn):
        if self.current_page < self.total_pages - 1:
            self.current_page += 1
            self._update_nav()
            self._scroll_to_page(self.current_page)

    def _on_zoom_in(self, btn):
        if self._zoom_index < len(self.ZOOM_LEVELS) - 1:
            self._zoom_index += 1
            self._apply_zoom()

    def _on_zoom_out(self, btn):
        if self._zoom_index > 0:
            self._zoom_index -= 1
            self._apply_zoom()

    def _on_fit_width(self, btn):
        """Fit the widest page to the scrolled window width."""
        if not self._page_sizes:
            return
        alloc_width = self.scrolled.get_width()
        if alloc_width <= 0:
            alloc_width = 700
        max_page_width = max(pw for pw, _ in self._page_sizes)
        padding = 60
        desired_zoom = (alloc_width - padding) / max_page_width

        # Find the closest zoom level
        best_idx = 0
        best_diff = abs(self.ZOOM_LEVELS[0] - desired_zoom)
        for idx, z in enumerate(self.ZOOM_LEVELS):
            diff = abs(z - desired_zoom)
            if diff < best_diff:
                best_diff = diff
                best_idx = idx
        self._zoom_index = best_idx
        self._apply_zoom()

    def _apply_zoom(self):
        """Refresh after zoom change."""
        self._update_drawing_area_size()
        self._update_nav()
        self.drawing_area.queue_draw()

    def _on_scroll(self, adj):
        """Called when the scroll position changes — redraw to render newly-visible pages
        and update the current page indicator."""
        self.drawing_area.queue_draw()
        # Update current page based on scroll position
        scroll_y = adj.get_value() + adj.get_page_size() / 3
        y = self._page_gap
        for i, (pw, ph) in enumerate(self._page_sizes):
            page_h = ph * self.zoom
            if scroll_y < y + page_h:
                if self.current_page != i:
                    self.current_page = i
                    self._update_nav()
                break
            y += page_h + self._page_gap

    def _update_nav(self):
        self.page_label.set_text(f"page {self.current_page + 1} of {self.total_pages}")
        self.prev_btn.set_sensitive(self.current_page > 0)
        self.next_btn.set_sensitive(self.current_page < self.total_pages - 1)
        pct = int(self.zoom * 100)
        self.zoom_label.set_text(f"{pct}%")

    def set_editing(self, enabled):
        """PDF is always read-only — this is a no-op."""
        pass

    def is_editing(self):
        return False

    def get_content(self):
        return None

    def get_cursor_position(self):
        return None

    def is_unsaved(self):
        return False

    def mark_saved(self):
        pass

    def get_file_type(self):
        return "pdf"

    def get_page_info(self):
        """Return page info string for status bar."""
        return f"{self.total_pages} pages"
