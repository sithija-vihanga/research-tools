"""
Presentation Generator for Research Paper Reader
Creates LaTeX Beamer presentations from selected highlights and screenshots
"""

import os
import subprocess
from datetime import datetime
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QTextEdit, QLineEdit, QFrame,
    QSplitter, QScrollArea, QMessageBox, QFileDialog, QCheckBox,
    QTabWidget, QTableWidget, QTableWidgetItem, QHeaderView,
    QComboBox, QGroupBox, QFormLayout, QProgressBar
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QPixmap, QColor, QFont

from database import (
    HIGHLIGHT_CATEGORIES, HighlightManager, FactManager,
    PaperManager, ScreenshotManager as DBScreenshotManager,
    PresentationManager
)

PRESENTATIONS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'presentations')


class SelectableItemCard(QFrame):
    """Card widget for selectable presentation items"""

    selection_changed = pyqtSignal(int, str, bool)  # item_id, item_type, selected

    def __init__(self, item_data: dict, item_type: str, parent=None):
        super().__init__(parent)
        self.item_data = item_data
        self.item_type = item_type
        self.item_id = item_data['id']
        self.setup_ui()

    def setup_ui(self):
        category = self.item_data.get('category', 'highly_relevant')
        cat_info = HIGHLIGHT_CATEGORIES.get(category, HIGHLIGHT_CATEGORIES.get('highly_relevant', {}))
        color = cat_info.get('color', '#888888')

        self.setStyleSheet(f"""
            SelectableItemCard {{
                background-color: #2d2d2d;
                border-left: 4px solid {color};
                border-radius: 4px;
                margin: 3px;
                padding: 8px;
            }}
            SelectableItemCard:hover {{
                background-color: #3d3d3d;
            }}
        """)

        layout = QHBoxLayout(self)
        layout.setSpacing(10)

        # Checkbox
        self.checkbox = QCheckBox()
        self.checkbox.setChecked(self.item_data.get('selected_for_presentation', 0) == 1)
        self.checkbox.stateChanged.connect(self.on_checkbox_changed)
        layout.addWidget(self.checkbox)

        # Content
        content_layout = QVBoxLayout()

        # Header
        header = QHBoxLayout()
        type_label = QLabel(self.item_type.upper())
        type_label.setStyleSheet(f"color: {color}; font-weight: bold; font-size: 10px;")
        header.addWidget(type_label)

        if self.item_data.get('paper_title'):
            paper_label = QLabel(self.item_data['paper_title'][:40] + '...' if len(self.item_data.get('paper_title', '')) > 40 else self.item_data.get('paper_title', ''))
            paper_label.setStyleSheet("color: #888888; font-size: 10px;")
            header.addWidget(paper_label)

        header.addStretch()

        page_label = QLabel(f"Page {self.item_data.get('page_number', 0) + 1}")
        page_label.setStyleSheet("color: #888888; font-size: 10px;")
        header.addWidget(page_label)

        content_layout.addLayout(header)

        # Text content
        if self.item_type == 'highlight':
            text = self.item_data.get('highlighted_text', '')[:200]
            if len(self.item_data.get('highlighted_text', '')) > 200:
                text += '...'
        else:
            text = self.item_data.get('description', '') or 'Screenshot'

        text_label = QLabel(text)
        text_label.setWordWrap(True)
        text_label.setStyleSheet("color: #e0e0e0; font-size: 11px;")
        content_layout.addWidget(text_label)

        layout.addLayout(content_layout, 1)

        # Thumbnail for screenshots
        if self.item_type == 'screenshot':
            thumb_label = QLabel()
            thumb_label.setFixedSize(60, 40)
            try:
                pixmap = QPixmap(self.item_data.get('image_path', ''))
                if not pixmap.isNull():
                    scaled = pixmap.scaled(60, 40, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                    thumb_label.setPixmap(scaled)
            except:
                pass
            layout.addWidget(thumb_label)

    def on_checkbox_changed(self, state):
        selected = state == Qt.Checked
        self.selection_changed.emit(self.item_id, self.item_type, selected)


class PresentationGenerator(QWidget):
    """Presentation Generator widget"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.selected_highlights = []
        self.selected_screenshots = []
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.setStyleSheet("""
            QWidget {
                background-color: #1e1e1e;
                color: #e0e0e0;
            }
            QLineEdit, QTextEdit {
                background-color: #2d2d2d;
                color: #e0e0e0;
                border: 1px solid #3d3d3d;
                border-radius: 4px;
                padding: 8px;
            }
            QPushButton {
                background-color: #3498DB;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980B9;
            }
            QPushButton#generateBtn {
                background-color: #2ECC71;
                font-size: 14px;
                padding: 15px 30px;
            }
            QPushButton#generateBtn:hover {
                background-color: #27AE60;
            }
            QGroupBox {
                color: #ffffff;
                font-weight: bold;
                border: 1px solid #3d3d3d;
                border-radius: 4px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)

        # Header
        header = QHBoxLayout()
        title = QLabel("Presentation Generator")
        title.setStyleSheet("font-size: 20px; font-weight: bold; padding: 15px;")
        header.addWidget(title)
        header.addStretch()

        refresh_btn = QPushButton("Refresh Items")
        refresh_btn.clicked.connect(self.load_items)
        header.addWidget(refresh_btn)

        layout.addLayout(header)

        # Main splitter
        splitter = QSplitter(Qt.Horizontal)

        # Left panel - Item selection
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)

        # Presentation info
        info_group = QGroupBox("Presentation Info")
        info_layout = QFormLayout()

        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("Enter presentation title")
        self.title_edit.setText("Research Presentation")
        info_layout.addRow("Title:", self.title_edit)

        self.author_edit = QLineEdit()
        self.author_edit.setText("Sithija Vihanga Ranaraja")
        info_layout.addRow("Author:", self.author_edit)

        self.date_edit = QLineEdit()
        self.date_edit.setText(datetime.now().strftime("%B %d, %Y"))
        info_layout.addRow("Date:", self.date_edit)

        info_group.setLayout(info_layout)
        left_layout.addWidget(info_group)

        # Selection tabs
        selection_tabs = QTabWidget()
        selection_tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #3d3d3d;
                background-color: #252525;
            }
            QTabBar::tab {
                background-color: #2d2d2d;
                color: #888888;
                padding: 8px 16px;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
            }
            QTabBar::tab:selected {
                background-color: #3498DB;
                color: #ffffff;
            }
        """)

        # Highlights tab
        highlights_widget = QWidget()
        highlights_layout = QVBoxLayout(highlights_widget)

        # Filter controls
        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel("Filter:"))
        self.highlight_filter = QComboBox()
        self.highlight_filter.addItem("All Categories", "all")
        for key, value in HIGHLIGHT_CATEGORIES.items():
            self.highlight_filter.addItem(value['name'], key)
        self.highlight_filter.currentIndexChanged.connect(self.filter_highlights)
        self.highlight_filter.setStyleSheet("""
            QComboBox {
                background-color: #2d2d2d;
                color: #ffffff;
                border: 1px solid #3d3d3d;
                border-radius: 4px;
                padding: 5px;
            }
        """)
        filter_layout.addWidget(self.highlight_filter)

        select_all_btn = QPushButton("Select All")
        select_all_btn.clicked.connect(lambda: self.select_all_items('highlight', True))
        filter_layout.addWidget(select_all_btn)

        deselect_all_btn = QPushButton("Deselect All")
        deselect_all_btn.clicked.connect(lambda: self.select_all_items('highlight', False))
        filter_layout.addWidget(deselect_all_btn)

        highlights_layout.addLayout(filter_layout)

        self.highlights_scroll = QScrollArea()
        self.highlights_scroll.setWidgetResizable(True)
        self.highlights_scroll.setStyleSheet("QScrollArea { border: none; }")

        self.highlights_content = QWidget()
        self.highlights_content_layout = QVBoxLayout(self.highlights_content)
        self.highlights_content_layout.addStretch()
        self.highlights_scroll.setWidget(self.highlights_content)

        highlights_layout.addWidget(self.highlights_scroll)
        selection_tabs.addTab(highlights_widget, "Highlights")

        # Screenshots tab
        screenshots_widget = QWidget()
        screenshots_layout = QVBoxLayout(screenshots_widget)

        screen_filter_layout = QHBoxLayout()
        select_all_screen_btn = QPushButton("Select All")
        select_all_screen_btn.clicked.connect(lambda: self.select_all_items('screenshot', True))
        screen_filter_layout.addWidget(select_all_screen_btn)

        deselect_all_screen_btn = QPushButton("Deselect All")
        deselect_all_screen_btn.clicked.connect(lambda: self.select_all_items('screenshot', False))
        screen_filter_layout.addWidget(deselect_all_screen_btn)
        screen_filter_layout.addStretch()

        screenshots_layout.addLayout(screen_filter_layout)

        self.screenshots_scroll = QScrollArea()
        self.screenshots_scroll.setWidgetResizable(True)
        self.screenshots_scroll.setStyleSheet("QScrollArea { border: none; }")

        self.screenshots_content = QWidget()
        self.screenshots_content_layout = QVBoxLayout(self.screenshots_content)
        self.screenshots_content_layout.addStretch()
        self.screenshots_scroll.setWidget(self.screenshots_content)

        screenshots_layout.addWidget(self.screenshots_scroll)
        selection_tabs.addTab(screenshots_widget, "Screenshots")

        left_layout.addWidget(selection_tabs)
        splitter.addWidget(left_panel)

        # Right panel - Preview and generation
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)

        # Preview section
        preview_group = QGroupBox("Selected Items Preview")
        preview_layout = QVBoxLayout()

        self.preview_text = QTextEdit()
        self.preview_text.setReadOnly(True)
        self.preview_text.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                font-family: monospace;
            }
        """)
        preview_layout.addWidget(self.preview_text)

        preview_group.setLayout(preview_layout)
        right_layout.addWidget(preview_group)

        # Stats
        stats_layout = QHBoxLayout()
        self.stats_label = QLabel("Selected: 0 highlights, 0 screenshots")
        self.stats_label.setStyleSheet("color: #888888;")
        stats_layout.addWidget(self.stats_label)
        stats_layout.addStretch()
        right_layout.addLayout(stats_layout)

        # Generate buttons
        gen_layout = QHBoxLayout()

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid #3d3d3d;
                border-radius: 4px;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: #2ECC71;
            }
        """)
        gen_layout.addWidget(self.progress_bar)

        gen_layout.addStretch()

        preview_latex_btn = QPushButton("Preview LaTeX")
        preview_latex_btn.clicked.connect(self.preview_latex)
        gen_layout.addWidget(preview_latex_btn)

        generate_btn = QPushButton("Generate Presentation")
        generate_btn.setObjectName("generateBtn")
        generate_btn.clicked.connect(self.generate_presentation)
        gen_layout.addWidget(generate_btn)

        right_layout.addLayout(gen_layout)

        splitter.addWidget(right_panel)
        splitter.setSizes([500, 600])

        layout.addWidget(splitter)

        # Load initial items
        self.load_items()

    def load_items(self):
        """Load highlights and screenshots from database"""
        self.load_highlights()
        self.load_screenshots()
        self.update_preview()

    def load_highlights(self, category: str = None):
        """Load highlights"""
        # Clear existing
        while self.highlights_content_layout.count() > 1:
            item = self.highlights_content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if category and category != 'all':
            highlights = HighlightManager.get_highlights_by_category(category)
        else:
            highlights = HighlightManager.get_all_highlights()

        for h in highlights:
            card = SelectableItemCard(h, 'highlight')
            card.selection_changed.connect(self.on_item_selection_changed)
            self.highlights_content_layout.insertWidget(
                self.highlights_content_layout.count() - 1, card
            )

    def load_screenshots(self):
        """Load screenshots"""
        # Clear existing
        while self.screenshots_content_layout.count() > 1:
            item = self.screenshots_content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        screenshots = DBScreenshotManager.get_all_screenshots()

        for s in screenshots:
            card = SelectableItemCard(s, 'screenshot')
            card.selection_changed.connect(self.on_item_selection_changed)
            self.screenshots_content_layout.insertWidget(
                self.screenshots_content_layout.count() - 1, card
            )

    def filter_highlights(self):
        """Filter highlights by category"""
        category = self.highlight_filter.currentData()
        self.load_highlights(category)

    def on_item_selection_changed(self, item_id: int, item_type: str, selected: bool):
        """Handle item selection change"""
        if item_type == 'highlight':
            HighlightManager.toggle_presentation_selection(item_id, selected)
        # Note: Screenshots would need similar functionality

        self.update_preview()

    def select_all_items(self, item_type: str, selected: bool):
        """Select or deselect all items of a type"""
        if item_type == 'highlight':
            layout = self.highlights_content_layout
        else:
            layout = self.screenshots_content_layout

        for i in range(layout.count()):
            item = layout.itemAt(i)
            if item and item.widget():
                widget = item.widget()
                if isinstance(widget, SelectableItemCard):
                    widget.checkbox.setChecked(selected)

    def update_preview(self):
        """Update the preview text"""
        selected_highlights = HighlightManager.get_selected_for_presentation()

        # Update stats
        self.stats_label.setText(f"Selected: {len(selected_highlights)} highlights")

        # Build preview text
        preview = "=== PRESENTATION STRUCTURE ===\n\n"

        if selected_highlights:
            # Group by paper
            papers = {}
            for h in selected_highlights:
                paper_title = h.get('paper_title', 'Unknown Paper')
                if paper_title not in papers:
                    papers[paper_title] = []
                papers[paper_title].append(h)

            for paper_title, highlights in papers.items():
                preview += f"## {paper_title}\n"
                for h in highlights:
                    cat_info = HIGHLIGHT_CATEGORIES.get(h['category'], {})
                    cat_name = cat_info.get('name', h['category'])
                    text = h['highlighted_text'][:100] + '...' if len(h['highlighted_text']) > 100 else h['highlighted_text']
                    preview += f"  - [{cat_name}] Page {h['page_number'] + 1}: {text}\n"
                preview += "\n"
        else:
            preview += "No items selected.\n\nSelect highlights and screenshots from the left panel to include in your presentation."

        self.preview_text.setText(preview)

    def preview_latex(self):
        """Show LaTeX preview"""
        latex = self.generate_latex_content()
        self.preview_text.setText(latex)

    def generate_latex_content(self) -> str:
        """Generate LaTeX content for the presentation"""
        title = self.title_edit.text() or "Research Presentation"
        author = self.author_edit.text() or "Sithija Vihanga Ranaraja"
        date = self.date_edit.text() or datetime.now().strftime("%B %d, %Y")

        selected_highlights = HighlightManager.get_selected_for_presentation()

        latex = r"""\documentclass[11pt,aspectratio=169]{beamer}
\usetheme{Madrid}
\usecolortheme{seahorse}
\usepackage[utf8]{inputenc}
\usepackage{graphicx}
\usepackage{booktabs}
\usepackage{hyperref}

\title{""" + self.escape_latex(title) + r"""}
\author{""" + self.escape_latex(author) + r"""}
\date{""" + self.escape_latex(date) + r"""}

\begin{document}

\begin{frame}
\titlepage
\end{frame}

\begin{frame}{Contents}
\tableofcontents
\end{frame}

"""

        # Group highlights by paper
        papers = {}
        for h in selected_highlights:
            paper_title = h.get('paper_title', 'Unknown Paper')
            if paper_title not in papers:
                papers[paper_title] = []
            papers[paper_title].append(h)

        for paper_title, highlights in papers.items():
            latex += r"\section{" + self.escape_latex(paper_title[:50]) + r"}" + "\n\n"

            # Group by category within paper
            by_category = {}
            for h in highlights:
                cat = h.get('category', 'important')
                if cat not in by_category:
                    by_category[cat] = []
                by_category[cat].append(h)

            for cat, cat_highlights in by_category.items():
                cat_info = HIGHLIGHT_CATEGORIES.get(cat, {})
                cat_name = cat_info.get('name', cat)

                latex += r"\begin{frame}{" + self.escape_latex(cat_name) + r"}" + "\n"
                latex += r"\begin{itemize}" + "\n"

                for h in cat_highlights[:5]:  # Limit to 5 per slide
                    text = h['highlighted_text'][:300]
                    if len(h['highlighted_text']) > 300:
                        text += '...'
                    latex += r"  \item " + self.escape_latex(text) + "\n"
                    latex += r"  \textcolor{gray}{\tiny (Page " + str(h['page_number'] + 1) + r")}" + "\n"

                latex += r"\end{itemize}" + "\n"
                latex += r"\end{frame}" + "\n\n"

                # If more than 5 highlights, create additional slides
                if len(cat_highlights) > 5:
                    for i in range(5, len(cat_highlights), 5):
                        latex += r"\begin{frame}{" + self.escape_latex(cat_name) + r" (cont.)}" + "\n"
                        latex += r"\begin{itemize}" + "\n"
                        for h in cat_highlights[i:i+5]:
                            text = h['highlighted_text'][:300]
                            latex += r"  \item " + self.escape_latex(text) + "\n"
                        latex += r"\end{itemize}" + "\n"
                        latex += r"\end{frame}" + "\n\n"

        # References slide
        latex += r"""
\section{References}

\begin{frame}{References}
\begin{itemize}
"""
        for paper_title in papers.keys():
            latex += r"  \item " + self.escape_latex(paper_title) + "\n"

        latex += r"""
\end{itemize}
\end{frame}

\begin{frame}
\centering
\Huge Thank You!
\end{frame}

\end{document}
"""

        return latex

    def escape_latex(self, text: str) -> str:
        """Escape special LaTeX characters"""
        if not text:
            return ""
        replacements = {
            '\\': r'\textbackslash{}',
            '&': r'\&',
            '%': r'\%',
            '$': r'\$',
            '#': r'\#',
            '_': r'\_',
            '{': r'\{',
            '}': r'\}',
            '~': r'\textasciitilde{}',
            '^': r'\textasciicircum{}',
        }
        for char, replacement in replacements.items():
            text = text.replace(char, replacement)
        return text

    def generate_presentation(self):
        """Generate the presentation files"""
        selected_highlights = HighlightManager.get_selected_for_presentation()

        if not selected_highlights:
            QMessageBox.warning(self, "No Items", "Please select at least one highlight or screenshot.")
            return

        # Create presentations directory
        os.makedirs(PRESENTATIONS_DIR, exist_ok=True)

        # Get save location
        title = self.title_edit.text() or "presentation"
        safe_title = "".join(c for c in title if c.isalnum() or c in ' _-').strip()
        safe_title = safe_title.replace(' ', '_')
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        default_name = f"{safe_title}_{timestamp}"
        default_path = os.path.join(PRESENTATIONS_DIR, default_name)

        save_path = QFileDialog.getExistingDirectory(
            self, "Select Output Folder",
            PRESENTATIONS_DIR
        )

        if not save_path:
            return

        output_dir = os.path.join(save_path, default_name)
        os.makedirs(output_dir, exist_ok=True)

        try:
            self.progress_bar.setVisible(True)
            self.progress_bar.setValue(20)

            # Generate LaTeX file
            latex_content = self.generate_latex_content()
            tex_file = os.path.join(output_dir, f"{safe_title}.tex")

            with open(tex_file, 'w', encoding='utf-8') as f:
                f.write(latex_content)

            self.progress_bar.setValue(50)

            # Try to compile with pdflatex
            pdf_file = None
            try:
                result = subprocess.run(
                    ['pdflatex', '-interaction=nonstopmode', '-output-directory', output_dir, tex_file],
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                # Run twice for TOC
                subprocess.run(
                    ['pdflatex', '-interaction=nonstopmode', '-output-directory', output_dir, tex_file],
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                pdf_file = os.path.join(output_dir, f"{safe_title}.pdf")
                if not os.path.exists(pdf_file):
                    pdf_file = None
            except (subprocess.TimeoutExpired, FileNotFoundError):
                # pdflatex not available or timed out
                pass

            self.progress_bar.setValue(90)

            # Save to database
            pres_id = PresentationManager.create_presentation(
                name=title,
                description=f"Generated from {len(selected_highlights)} highlights",
                author=self.author_edit.text()
            )
            PresentationManager.update_presentation_output(pres_id, output_dir)

            self.progress_bar.setValue(100)
            self.progress_bar.setVisible(False)

            # Show success message
            msg = f"Presentation generated successfully!\n\nOutput folder: {output_dir}\n\nFiles created:\n- {safe_title}.tex"
            if pdf_file and os.path.exists(pdf_file):
                msg += f"\n- {safe_title}.pdf"
            else:
                msg += "\n\nNote: PDF compilation requires pdflatex. Install texlive-latex-base to compile."

            QMessageBox.information(self, "Success", msg)

        except Exception as e:
            self.progress_bar.setVisible(False)
            QMessageBox.critical(self, "Error", f"Failed to generate presentation: {str(e)}")
