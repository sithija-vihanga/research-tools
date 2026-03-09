"""
PDF Viewer component with highlighting capability
Supports drag and drop for PDF files
"""

import fitz  # PyMuPDF
import os
from datetime import datetime
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QScrollArea, QLabel,
    QPushButton, QToolBar, QAction, QSpinBox, QComboBox, QMenu,
    QFileDialog, QMessageBox, QRubberBand, QApplication, QFrame
)
from PyQt5.QtCore import Qt, QRect, QPoint, pyqtSignal, QSize, QMimeData
from PyQt5.QtGui import QPixmap, QImage, QPainter, QColor, QPen, QCursor, QDragEnterEvent, QDropEvent

from database import HIGHLIGHT_CATEGORIES, PaperManager, HighlightManager

# Default folder for highlighted PDFs
HIGHLIGHTED_PDFS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'highlighted_papers')


class DropZone(QFrame):
    """Drop zone widget shown when no PDF is loaded"""

    file_dropped = pyqtSignal(str)  # Emits file path

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setup_ui()

    def setup_ui(self):
        self.setStyleSheet("""
            DropZone {
                background-color: #1e1e1e;
                border: 3px dashed #3d3d3d;
                border-radius: 20px;
                margin: 40px;
            }
            DropZone:hover {
                border-color: #3498DB;
                background-color: #252525;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)

        # Icon (using text as placeholder)
        icon_label = QLabel("PDF")
        icon_label.setStyleSheet("""
            font-size: 48px;
            font-weight: bold;
            color: #3498DB;
            background: transparent;
        """)
        icon_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon_label)

        # Main text
        text_label = QLabel("Drag & Drop PDF Here")
        text_label.setStyleSheet("""
            font-size: 24px;
            font-weight: bold;
            color: #e0e0e0;
            background: transparent;
            margin-top: 20px;
        """)
        text_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(text_label)

        # Sub text
        sub_label = QLabel("or click 'Open PDF' button above")
        sub_label.setStyleSheet("""
            font-size: 14px;
            color: #888888;
            background: transparent;
            margin-top: 10px;
        """)
        sub_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(sub_label)

        # Supported formats
        format_label = QLabel("Supported: .pdf files")
        format_label.setStyleSheet("""
            font-size: 12px;
            color: #666666;
            background: transparent;
            margin-top: 20px;
        """)
        format_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(format_label)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            for url in urls:
                if url.toLocalFile().lower().endswith('.pdf'):
                    event.acceptProposedAction()
                    self.setStyleSheet("""
                        DropZone {
                            background-color: #2d3e2d;
                            border: 3px dashed #2ECC71;
                            border-radius: 20px;
                            margin: 40px;
                        }
                    """)
                    return
        event.ignore()

    def dragLeaveEvent(self, event):
        self.setStyleSheet("""
            DropZone {
                background-color: #1e1e1e;
                border: 3px dashed #3d3d3d;
                border-radius: 20px;
                margin: 40px;
            }
            DropZone:hover {
                border-color: #3498DB;
                background-color: #252525;
            }
        """)

    def dropEvent(self, event: QDropEvent):
        self.setStyleSheet("""
            DropZone {
                background-color: #1e1e1e;
                border: 3px dashed #3d3d3d;
                border-radius: 20px;
                margin: 40px;
            }
        """)

        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            for url in urls:
                file_path = url.toLocalFile()
                if file_path.lower().endswith('.pdf'):
                    self.file_dropped.emit(file_path)
                    event.acceptProposedAction()
                    return
        event.ignore()


class PDFPageLabel(QLabel):
    """Custom label for displaying PDF page with selection capability"""

    selection_made = pyqtSignal(QRect, str)  # rect, selected_text
    context_menu_requested = pyqtSignal(QPoint, QRect)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)  # Allow focus for mouse events
        self.setCursor(QCursor(Qt.CrossCursor))  # Show crosshair cursor for selection
        self.rubber_band = None
        self.origin = QPoint()
        self.current_rect = QRect()
        self.page = None
        self.zoom = 1.0
        self.highlights = []  # List of (rect, color) tuples
        self.is_selecting = False  # Track selection state

    def set_page(self, page, zoom=1.0):
        """Set the PDF page"""
        self.page = page
        self.zoom = zoom
        self.highlights = []
        self.current_rect = QRect()  # Reset selection when page changes

    def add_highlight(self, rect, color):
        """Add a highlight rectangle"""
        self.highlights.append((rect, color))

    def clear_highlights(self):
        """Clear all highlights"""
        self.highlights = []

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.is_selecting = True
            self.origin = event.pos()
            if self.rubber_band is None:
                self.rubber_band = QRubberBand(QRubberBand.Rectangle, self)
            self.rubber_band.setGeometry(QRect(self.origin, QSize()))
            self.rubber_band.show()
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.is_selecting and self.rubber_band:
            self.rubber_band.setGeometry(QRect(self.origin, event.pos()).normalized())
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.is_selecting:
            self.is_selecting = False
            if self.rubber_band:
                self.current_rect = self.rubber_band.geometry()
                self.rubber_band.hide()

                if self.current_rect.width() > 5 and self.current_rect.height() > 5:
                    # Get selected text from page
                    if self.page:
                        # Convert widget coordinates to PDF coordinates
                        pdf_rect = fitz.Rect(
                            self.current_rect.x() / self.zoom,
                            self.current_rect.y() / self.zoom,
                            (self.current_rect.x() + self.current_rect.width()) / self.zoom,
                            (self.current_rect.y() + self.current_rect.height()) / self.zoom
                        )
                        text = self.page.get_text("text", clip=pdf_rect)
                        self.selection_made.emit(self.current_rect, text.strip())
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def contextMenuEvent(self, event):
        if self.current_rect.width() > 5 and self.current_rect.height() > 5:
            self.context_menu_requested.emit(event.globalPos(), self.current_rect)


class PDFViewer(QWidget):
    """PDF Viewer widget with highlighting support and drag & drop"""

    highlight_created = pyqtSignal(dict)  # Emits highlight data
    text_selected = pyqtSignal(str, int, tuple)  # text, page_num, rect
    file_opened = pyqtSignal(str)  # Emits file path when opened
    screenshot_captured = pyqtSignal(object, int, int)  # pixmap, paper_id, page_number (for cropped screenshots)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.doc = None
        self.current_page = 0
        self.zoom = 1.5
        self.paper_id = None
        self.file_path = None
        self.current_category = 'highly_relevant'
        self.page_highlights = {}  # page_num: [(rect, color, highlight_id), ...]

        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Toolbar
        self.toolbar = QToolBar()
        self.toolbar.setStyleSheet("""
            QToolBar {
                background-color: #1e1e1e;
                border: none;
                padding: 5px;
                spacing: 10px;
            }
            QToolButton {
                background-color: #2d2d2d;
                color: #ffffff;
                border: 1px solid #3d3d3d;
                border-radius: 4px;
                padding: 5px 10px;
            }
            QToolButton:hover {
                background-color: #3d3d3d;
            }
            QSpinBox, QComboBox {
                background-color: #2d2d2d;
                color: #ffffff;
                border: 1px solid #3d3d3d;
                border-radius: 4px;
                padding: 3px;
            }
        """)

        # Open file button
        open_action = QAction("Open PDF", self)
        open_action.triggered.connect(self.open_file)
        self.toolbar.addAction(open_action)

        self.toolbar.addSeparator()

        # Navigation
        prev_action = QAction("< Prev", self)
        prev_action.triggered.connect(self.prev_page)
        self.toolbar.addAction(prev_action)

        self.page_spin = QSpinBox()
        self.page_spin.setMinimum(1)
        self.page_spin.valueChanged.connect(self.go_to_page)
        self.toolbar.addWidget(self.page_spin)

        self.page_label = QLabel(" / 0")
        self.page_label.setStyleSheet("color: #ffffff; padding: 0 10px;")
        self.toolbar.addWidget(self.page_label)

        next_action = QAction("Next >", self)
        next_action.triggered.connect(self.next_page)
        self.toolbar.addAction(next_action)

        self.toolbar.addSeparator()

        # Zoom controls
        zoom_out_action = QAction("Zoom -", self)
        zoom_out_action.triggered.connect(self.zoom_out)
        self.toolbar.addAction(zoom_out_action)

        zoom_in_action = QAction("Zoom +", self)
        zoom_in_action.triggered.connect(self.zoom_in)
        self.toolbar.addAction(zoom_in_action)

        self.toolbar.addSeparator()

        # Highlight category selector
        cat_label = QLabel("Highlight:")
        cat_label.setStyleSheet("color: #ffffff; padding: 0 5px;")
        self.toolbar.addWidget(cat_label)

        self.category_combo = QComboBox()
        for key, value in HIGHLIGHT_CATEGORIES.items():
            self.category_combo.addItem(value['name'], key)
        self.category_combo.currentIndexChanged.connect(self.on_category_changed)
        self.toolbar.addWidget(self.category_combo)

        self.toolbar.addSeparator()

        # Highlight selection button
        highlight_action = QAction("Highlight Selection", self)
        highlight_action.triggered.connect(self.highlight_current_selection)
        self.toolbar.addAction(highlight_action)

        # Screenshot button
        screenshot_action = QAction("Screenshot", self)
        screenshot_action.triggered.connect(self.take_screenshot)
        self.toolbar.addAction(screenshot_action)

        # Save highlighted PDF button
        save_pdf_action = QAction("Save Highlighted PDF", self)
        save_pdf_action.triggered.connect(self.save_highlighted_pdf)
        self.toolbar.addAction(save_pdf_action)

        layout.addWidget(self.toolbar)

        # Stacked container for drop zone and PDF viewer
        self.content_container = QWidget()
        self.content_layout = QVBoxLayout(self.content_container)
        self.content_layout.setContentsMargins(0, 0, 0, 0)

        # Drop zone (shown when no PDF is loaded)
        self.drop_zone = DropZone()
        self.drop_zone.file_dropped.connect(self.open_file)
        self.content_layout.addWidget(self.drop_zone)

        # Scroll area for PDF page
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(False)  # Don't resize - we control size via pixmap
        self.scroll_area.setAcceptDrops(True)
        self.scroll_area.setAlignment(Qt.AlignCenter)
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                background-color: #1a1a1a;
                border: none;
            }
            QScrollBar:vertical, QScrollBar:horizontal {
                background-color: #2d2d2d;
                width: 12px;
                height: 12px;
            }
            QScrollBar::handle:vertical, QScrollBar::handle:horizontal {
                background-color: #4d4d4d;
                border-radius: 6px;
            }
        """)

        # Page display
        self.page_label_widget = PDFPageLabel()
        self.page_label_widget.setAlignment(Qt.AlignCenter)
        self.page_label_widget.selection_made.connect(self.on_selection_made)
        self.page_label_widget.context_menu_requested.connect(self.show_context_menu)

        self.scroll_area.setWidget(self.page_label_widget)

        # Ensure viewport doesn't intercept mouse events
        self.scroll_area.viewport().setMouseTracking(True)
        self.scroll_area.hide()  # Hidden until PDF is loaded
        self.content_layout.addWidget(self.scroll_area)

        layout.addWidget(self.content_container)

    def dragEnterEvent(self, event: QDragEnterEvent):
        """Handle drag enter event"""
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            for url in urls:
                if url.toLocalFile().lower().endswith('.pdf'):
                    event.acceptProposedAction()
                    return
        event.ignore()

    def dropEvent(self, event: QDropEvent):
        """Handle drop event"""
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            for url in urls:
                file_path = url.toLocalFile()
                if file_path.lower().endswith('.pdf'):
                    self.open_file(file_path)
                    event.acceptProposedAction()
                    return
        event.ignore()

    def open_file(self, file_path=None):
        """Open a PDF file"""
        # Handle case where triggered signal sends boolean instead of path
        if file_path is None or isinstance(file_path, bool):
            file_path, _ = QFileDialog.getOpenFileName(
                self, "Open PDF", "", "PDF Files (*.pdf)"
            )

        if file_path:
            try:
                self.doc = fitz.open(file_path)
                self.file_path = file_path
                self.current_page = 0
                self.page_spin.setMaximum(len(self.doc))
                self.page_label.setText(f" / {len(self.doc)}")

                # Register paper in database
                title = self.doc.metadata.get('title', '') or file_path.split('/')[-1]
                authors = self.doc.metadata.get('author', '')
                existing = PaperManager.get_paper_by_path(file_path)
                if existing:
                    self.paper_id = existing['id']
                else:
                    self.paper_id = PaperManager.add_paper(title, file_path, authors)

                # Load existing highlights
                self.load_highlights()
                self.render_page()

                # Show PDF viewer, hide drop zone
                self.drop_zone.hide()
                self.scroll_area.show()

                # Emit signal
                self.file_opened.emit(file_path)

                return True
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to open PDF: {str(e)}")
                return False
        return False

    def load_highlights(self):
        """Load highlights from database"""
        if not self.paper_id:
            return

        self.page_highlights = {}
        highlights = HighlightManager.get_highlights_by_paper(self.paper_id)

        for h in highlights:
            page_num = h['page_number']
            if page_num not in self.page_highlights:
                self.page_highlights[page_num] = []

            rect = None
            if all(h.get(k) is not None for k in ['rect_x0', 'rect_y0', 'rect_x1', 'rect_y1']):
                rect = (h['rect_x0'], h['rect_y0'], h['rect_x1'], h['rect_y1'])

            color = HIGHLIGHT_CATEGORIES.get(h['category'], {}).get('color', '#FFFF00')
            self.page_highlights[page_num].append({
                'rect': rect,
                'color': color,
                'id': h['id'],
                'category': h['category'],
                'text': h['highlighted_text']
            })

    def render_page(self):
        """Render the current page"""
        if not self.doc:
            return

        page = self.doc[self.current_page]
        self.page_label_widget.set_page(page, self.zoom)

        # Create pixmap
        mat = fitz.Matrix(self.zoom, self.zoom)
        pix = page.get_pixmap(matrix=mat)

        # Convert to QImage
        img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(img)

        # Draw highlights on pixmap
        if self.current_page in self.page_highlights:
            painter = QPainter(pixmap)
            for highlight in self.page_highlights[self.current_page]:
                if highlight['rect']:
                    color = QColor(highlight['color'])
                    color.setAlpha(80)  # Semi-transparent
                    painter.fillRect(
                        int(highlight['rect'][0] * self.zoom),
                        int(highlight['rect'][1] * self.zoom),
                        int((highlight['rect'][2] - highlight['rect'][0]) * self.zoom),
                        int((highlight['rect'][3] - highlight['rect'][1]) * self.zoom),
                        color
                    )
                    # Draw border
                    pen = QPen(QColor(highlight['color']))
                    pen.setWidth(2)
                    painter.setPen(pen)
                    painter.drawRect(
                        int(highlight['rect'][0] * self.zoom),
                        int(highlight['rect'][1] * self.zoom),
                        int((highlight['rect'][2] - highlight['rect'][0]) * self.zoom),
                        int((highlight['rect'][3] - highlight['rect'][1]) * self.zoom)
                    )
            painter.end()

        self.page_label_widget.setPixmap(pixmap)
        # Resize label to match pixmap size for proper mouse coordinates
        self.page_label_widget.resize(pixmap.size())
        self.page_label_widget.setMinimumSize(pixmap.size())
        self.page_spin.setValue(self.current_page + 1)

    def next_page(self):
        if self.doc and self.current_page < len(self.doc) - 1:
            self.current_page += 1
            self.render_page()

    def prev_page(self):
        if self.doc and self.current_page > 0:
            self.current_page -= 1
            self.render_page()

    def go_to_page(self, page_num):
        if self.doc and 0 < page_num <= len(self.doc):
            self.current_page = page_num - 1
            self.render_page()

    def zoom_in(self):
        self.zoom = min(4.0, self.zoom + 0.25)
        self.render_page()

    def zoom_out(self):
        self.zoom = max(0.5, self.zoom - 0.25)
        self.render_page()

    def on_category_changed(self, index):
        self.current_category = self.category_combo.currentData()

    def highlight_current_selection(self, _=None):
        """Highlight the currently selected area with the current category"""
        if not self.doc or not self.paper_id:
            QMessageBox.warning(self, "No PDF", "Please open a PDF first.")
            return

        current_rect = self.page_label_widget.current_rect
        if current_rect.width() > 5 and current_rect.height() > 5:
            self.create_highlight(current_rect, self.current_category)
        else:
            QMessageBox.information(
                self, "No Selection",
                "Please select text on the PDF first:\n\n"
                "1. Click and drag to select an area\n"
                "2. Click 'Highlight Selection' or right-click for options"
            )

    def on_selection_made(self, rect, text):
        """Handle text selection"""
        if text:
            # Convert rect to PDF coordinates
            pdf_rect = (
                rect.x() / self.zoom,
                rect.y() / self.zoom,
                (rect.x() + rect.width()) / self.zoom,
                (rect.y() + rect.height()) / self.zoom
            )
            self.text_selected.emit(text, self.current_page, pdf_rect)

    def show_context_menu(self, pos, rect):
        """Show context menu for highlight options"""
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #2d2d2d;
                color: #ffffff;
                border: 1px solid #3d3d3d;
            }
            QMenu::item:selected {
                background-color: #3d3d3d;
            }
        """)

        # Add highlight options for each category
        for key, value in HIGHLIGHT_CATEGORIES.items():
            action = menu.addAction(f"Highlight as {value['name']}")
            action.setData(key)

        menu.addSeparator()
        screenshot_action = menu.addAction("Take Screenshot of Selection")

        action = menu.exec_(pos)
        if action:
            if action == screenshot_action:
                self.take_screenshot_selection(rect)
            else:
                category = action.data()
                if category:
                    self.create_highlight(rect, category)

    def create_highlight(self, rect, category):
        """Create a highlight and save to database"""
        if not self.paper_id or not self.doc:
            return

        page = self.doc[self.current_page]

        # Convert rect to PDF coordinates
        pdf_rect = fitz.Rect(
            rect.x() / self.zoom,
            rect.y() / self.zoom,
            (rect.x() + rect.width()) / self.zoom,
            (rect.y() + rect.height()) / self.zoom
        )

        text = page.get_text("text", clip=pdf_rect)

        if text.strip():
            rect_tuple = (pdf_rect.x0, pdf_rect.y0, pdf_rect.x1, pdf_rect.y1)

            highlight_id = HighlightManager.add_highlight(
                paper_id=self.paper_id,
                category=category,
                highlighted_text=text.strip(),
                page_number=self.current_page,
                rect=rect_tuple
            )

            # Add to local highlights
            if self.current_page not in self.page_highlights:
                self.page_highlights[self.current_page] = []

            color = HIGHLIGHT_CATEGORIES[category]['color']
            self.page_highlights[self.current_page].append({
                'rect': rect_tuple,
                'color': color,
                'id': highlight_id,
                'category': category,
                'text': text.strip()
            })

            # Re-render page with highlight
            self.render_page()

            # Emit signal for side panel
            self.highlight_created.emit({
                'id': highlight_id,
                'text': text.strip(),
                'category': category,
                'page': self.current_page,
                'paper_id': self.paper_id
            })

    def take_screenshot(self):
        """Take screenshot of current page view"""
        if not self.doc:
            return None

        pixmap = self.page_label_widget.pixmap()
        if pixmap:
            return pixmap
        return None

    def take_screenshot_selection(self, rect):
        """Take screenshot of selected area"""
        if not self.doc or not self.paper_id:
            return None

        pixmap = self.page_label_widget.pixmap()
        if pixmap:
            cropped = pixmap.copy(rect)
            # Emit signal so main window can show save dialog
            self.screenshot_captured.emit(cropped, self.paper_id, self.current_page)
            return cropped
        return None

    def get_current_page_info(self):
        """Get current page information"""
        if not self.doc:
            return None

        return {
            'page_number': self.current_page,
            'total_pages': len(self.doc),
            'paper_id': self.paper_id,
            'file_path': self.file_path
        }

    def save_highlighted_pdf(self, save_path=None):
        """Save PDF with highlights burned in"""
        if not self.doc or not self.paper_id:
            QMessageBox.warning(self, "No PDF", "Please open a PDF first.")
            return None

        # Get all highlights for this paper
        highlights = HighlightManager.get_highlights_by_paper(self.paper_id)

        if not highlights:
            QMessageBox.information(self, "No Highlights", "This paper has no highlights to save.")
            return None

        # Create highlighted_papers directory if it doesn't exist
        os.makedirs(HIGHLIGHTED_PDFS_DIR, exist_ok=True)

        # Get save path
        if save_path is None or isinstance(save_path, bool):
            original_name = os.path.basename(self.file_path)
            base_name = os.path.splitext(original_name)[0]
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            default_name = f"{base_name}_highlighted_{timestamp}.pdf"
            default_path = os.path.join(HIGHLIGHTED_PDFS_DIR, default_name)

            save_path, _ = QFileDialog.getSaveFileName(
                self, "Save Highlighted PDF",
                default_path,
                "PDF Files (*.pdf)"
            )

        if not save_path:
            return None

        try:
            # Create a copy of the document
            new_doc = fitz.open(self.file_path)

            # Add highlight annotations to each page
            for h in highlights:
                page_num = h['page_number']
                if page_num < len(new_doc):
                    page = new_doc[page_num]

                    # Get the rectangle if available
                    if all(h.get(k) is not None for k in ['rect_x0', 'rect_y0', 'rect_x1', 'rect_y1']):
                        rect = fitz.Rect(h['rect_x0'], h['rect_y0'], h['rect_x1'], h['rect_y1'])

                        # Get category color
                        cat_info = HIGHLIGHT_CATEGORIES.get(h['category'], {})
                        color_hex = cat_info.get('color', '#FFFF00')

                        # Convert hex to RGB (0-1 range)
                        color_hex = color_hex.lstrip('#')
                        r = int(color_hex[0:2], 16) / 255
                        g = int(color_hex[2:4], 16) / 255
                        b = int(color_hex[4:6], 16) / 255

                        # Add highlight annotation
                        highlight_annot = page.add_highlight_annot(rect)
                        highlight_annot.set_colors(stroke=(r, g, b))
                        highlight_annot.update()

                        # Add a note annotation if there's an explanation
                        if h.get('explanation'):
                            note_annot = page.add_text_annot(
                                fitz.Point(rect.x1 + 5, rect.y0),
                                h['explanation'],
                                icon="Note"
                            )
                            note_annot.set_colors(stroke=(r, g, b))
                            note_annot.update()

            # Save the document
            new_doc.save(save_path)
            new_doc.close()

            # Update database with saved path
            PaperManager.update_highlighted_pdf_path(self.paper_id, save_path)

            QMessageBox.information(
                self, "PDF Saved",
                f"Highlighted PDF saved to:\n{save_path}"
            )

            return save_path

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save PDF: {str(e)}")
            return None
