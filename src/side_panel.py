"""
Side Panel for displaying highlights and explanations
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit,
    QPushButton, QScrollArea, QFrame, QSplitter, QTabWidget,
    QLineEdit, QComboBox, QListWidget, QListWidgetItem, QMessageBox,
    QSpinBox, QFormLayout, QGroupBox, QCheckBox
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont, QColor

from database import (
    HIGHLIGHT_CATEGORIES, HighlightManager, FactManager, PaperManager
)


class PaperInfoPanel(QFrame):
    """Panel for displaying and editing paper metadata"""

    info_saved = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.paper_id = None
        self.setup_ui()

    def setup_ui(self):
        self.setStyleSheet("""
            QFrame {
                background-color: #252525;
            }
            QLabel {
                color: #e0e0e0;
            }
            QLineEdit, QTextEdit, QSpinBox {
                background-color: #1e1e1e;
                color: #e0e0e0;
                border: 1px solid #3d3d3d;
                border-radius: 4px;
                padding: 5px;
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

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        # Scroll area for content
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setSpacing(15)

        # Paper info section
        info_group = QGroupBox("Paper Information")
        info_layout = QFormLayout()

        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("Paper title")
        info_layout.addRow("Title:", self.title_edit)

        self.authors_edit = QLineEdit()
        self.authors_edit.setPlaceholderText("Authors")
        info_layout.addRow("Authors:", self.authors_edit)

        self.doi_edit = QLineEdit()
        self.doi_edit.setPlaceholderText("10.xxxx/xxxxx")
        info_layout.addRow("DOI:", self.doi_edit)

        self.journal_edit = QLineEdit()
        self.journal_edit.setPlaceholderText("Journal name")
        info_layout.addRow("Journal:", self.journal_edit)

        self.year_spin = QSpinBox()
        self.year_spin.setRange(1900, 2100)
        self.year_spin.setValue(2024)
        info_layout.addRow("Year:", self.year_spin)

        info_group.setLayout(info_layout)
        content_layout.addWidget(info_group)

        # Citations section
        citations_group = QGroupBox("Citations")
        citations_layout = QFormLayout()

        self.citation_count = QSpinBox()
        self.citation_count.setRange(0, 1000000)
        citations_layout.addRow("Citation Count:", self.citation_count)

        self.citation_date = QLineEdit()
        self.citation_date.setPlaceholderText("Date retrieved (e.g., 2024-03-09)")
        citations_layout.addRow("As of Date:", self.citation_date)

        citations_group.setLayout(citations_layout)
        content_layout.addWidget(citations_group)

        # References section
        refs_group = QGroupBox("References / Bibliography")
        refs_layout = QVBoxLayout()

        refs_label = QLabel("Paste references from the paper:")
        refs_label.setStyleSheet("color: #888888; font-size: 11px;")
        refs_layout.addWidget(refs_label)

        self.references_edit = QTextEdit()
        self.references_edit.setPlaceholderText("Paste the references section from the paper here...")
        self.references_edit.setMinimumHeight(100)
        refs_layout.addWidget(self.references_edit)

        refs_group.setLayout(refs_layout)
        content_layout.addWidget(refs_group)

        # My Suggestions section
        suggestions_group = QGroupBox("My Suggestions / Notes")
        suggestions_layout = QVBoxLayout()

        suggestions_label = QLabel("Your thoughts, suggestions, and observations:")
        suggestions_label.setStyleSheet("color: #888888; font-size: 11px;")
        suggestions_layout.addWidget(suggestions_label)

        self.suggestions_edit = QTextEdit()
        self.suggestions_edit.setPlaceholderText(
            "Write your suggestions, observations, critiques, or ideas here...\n\n"
            "Examples:\n"
            "- Key findings to use in your research\n"
            "- Methodology improvements\n"
            "- Questions to investigate further\n"
            "- How this relates to your work"
        )
        self.suggestions_edit.setMinimumHeight(150)
        suggestions_layout.addWidget(self.suggestions_edit)

        suggestions_group.setLayout(suggestions_layout)
        content_layout.addWidget(suggestions_group)

        # General notes section
        notes_group = QGroupBox("General Notes")
        notes_layout = QVBoxLayout()

        self.notes_edit = QTextEdit()
        self.notes_edit.setPlaceholderText("Additional notes about this paper...")
        self.notes_edit.setMinimumHeight(80)
        notes_layout.addWidget(self.notes_edit)

        notes_group.setLayout(notes_layout)
        content_layout.addWidget(notes_group)

        content_layout.addStretch()

        scroll.setWidget(content)
        layout.addWidget(scroll)

        # Save button
        save_btn = QPushButton("Save Paper Info")
        save_btn.setStyleSheet("""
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
        """)
        save_btn.clicked.connect(self.save_info)
        layout.addWidget(save_btn)

    def set_paper(self, paper_id: int):
        """Set the current paper and load its info"""
        self.paper_id = paper_id
        self.load_info()

    def load_info(self):
        """Load paper info from database"""
        if not self.paper_id:
            self.clear_fields()
            return

        paper = PaperManager.get_paper(self.paper_id)
        if paper:
            self.title_edit.setText(paper.get('title', '') or '')
            self.authors_edit.setText(paper.get('authors', '') or '')
            self.doi_edit.setText(paper.get('doi', '') or '')
            self.journal_edit.setText(paper.get('journal', '') or '')
            self.year_spin.setValue(paper.get('publication_year', 2024) or 2024)
            self.citation_count.setValue(paper.get('citation_count', 0) or 0)
            self.citation_date.setText(paper.get('citation_date', '') or '')
            self.references_edit.setText(paper.get('references_text', '') or '')
            self.suggestions_edit.setText(paper.get('suggestions', '') or '')
            self.notes_edit.setText(paper.get('notes', '') or '')

    def clear_fields(self):
        """Clear all fields"""
        self.title_edit.clear()
        self.authors_edit.clear()
        self.doi_edit.clear()
        self.journal_edit.clear()
        self.year_spin.setValue(2024)
        self.citation_count.setValue(0)
        self.citation_date.clear()
        self.references_edit.clear()
        self.suggestions_edit.clear()
        self.notes_edit.clear()

    def save_info(self):
        """Save paper info to database"""
        if not self.paper_id:
            QMessageBox.warning(self, "No Paper", "Please open a paper first.")
            return

        try:
            PaperManager.update_paper_metadata(
                self.paper_id,
                suggestions=self.suggestions_edit.toPlainText(),
                references_text=self.references_edit.toPlainText(),
                citation_count=self.citation_count.value(),
                citation_date=self.citation_date.text(),
                doi=self.doi_edit.text(),
                publication_year=self.year_spin.value(),
                journal=self.journal_edit.text(),
                notes=self.notes_edit.toPlainText()
            )

            QMessageBox.information(self, "Saved", "Paper information saved successfully!")
            self.info_saved.emit()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save: {str(e)}")


class HighlightCard(QFrame):
    """Card widget to display a highlight"""

    explanation_saved = pyqtSignal(int, str)  # highlight_id, explanation
    fact_extracted = pyqtSignal(int, str, str)  # highlight_id, fact_text, category
    delete_requested = pyqtSignal(int)  # highlight_id
    presentation_toggled = pyqtSignal(int, bool)  # highlight_id, selected
    highlight_selected = pyqtSignal(int)  # highlight_id - emitted when clicked

    def __init__(self, highlight_data: dict, parent=None):
        super().__init__(parent)
        self.highlight_data = highlight_data
        self.highlight_id = highlight_data['id']
        self.is_selected = False
        self.setup_ui()
        self.setCursor(Qt.PointingHandCursor)

    def setup_ui(self):
        self.setFrameStyle(QFrame.StyledPanel)
        category = self.highlight_data.get('category', 'highly_relevant')
        cat_info = HIGHLIGHT_CATEGORIES.get(category, HIGHLIGHT_CATEGORIES['highly_relevant'])
        color = cat_info['color']

        self.setStyleSheet(f"""
            HighlightCard {{
                background-color: #2d2d2d;
                border-left: 4px solid {color};
                border-radius: 4px;
                margin: 5px;
                padding: 10px;
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        # Header with category badge
        header = QHBoxLayout()

        # Presentation checkbox
        self.pres_checkbox = QCheckBox()
        self.pres_checkbox.setToolTip("Add to presentation")
        self.pres_checkbox.setChecked(self.highlight_data.get('selected_for_presentation', 0) == 1)
        self.pres_checkbox.stateChanged.connect(self.on_presentation_toggle)
        self.pres_checkbox.setStyleSheet("""
            QCheckBox {
                spacing: 5px;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
            }
            QCheckBox::indicator:unchecked {
                border: 2px solid #888888;
                background: transparent;
                border-radius: 3px;
            }
            QCheckBox::indicator:checked {
                border: 2px solid #2ECC71;
                background: #2ECC71;
                border-radius: 3px;
            }
        """)
        header.addWidget(self.pres_checkbox)

        category_label = QLabel(cat_info['name'])
        category_label.setStyleSheet(f"""
            background-color: {color};
            color: #000000;
            padding: 2px 8px;
            border-radius: 3px;
            font-weight: bold;
            font-size: 11px;
        """)
        header.addWidget(category_label)

        page_label = QLabel(f"Page {self.highlight_data.get('page_number', 0) + 1}")
        page_label.setStyleSheet("color: #888888; font-size: 11px;")
        header.addWidget(page_label)

        header.addStretch()

        # Delete button
        delete_btn = QPushButton("x")
        delete_btn.setFixedSize(20, 20)
        delete_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #888888;
                border: none;
                font-weight: bold;
            }
            QPushButton:hover {
                color: #E74C3C;
            }
        """)
        delete_btn.clicked.connect(self.on_delete)
        header.addWidget(delete_btn)

        layout.addLayout(header)

        # Highlighted text
        text_label = QLabel(self.highlight_data.get('highlighted_text', '')[:300])
        text_label.setWordWrap(True)
        text_label.setStyleSheet("""
            color: #e0e0e0;
            font-size: 13px;
            padding: 5px;
            background-color: #1e1e1e;
            border-radius: 4px;
        """)
        layout.addWidget(text_label)

        # Explanation section
        exp_label = QLabel("Explanation / Notes:")
        exp_label.setStyleSheet("color: #888888; font-size: 11px; margin-top: 5px;")
        layout.addWidget(exp_label)

        self.explanation_edit = QTextEdit()
        self.explanation_edit.setPlaceholderText("Add your explanation or notes here...")
        self.explanation_edit.setMaximumHeight(80)
        self.explanation_edit.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                color: #e0e0e0;
                border: 1px solid #3d3d3d;
                border-radius: 4px;
                padding: 5px;
            }
        """)
        existing_explanation = self.highlight_data.get('explanation', '')
        if existing_explanation:
            self.explanation_edit.setText(existing_explanation)
        layout.addWidget(self.explanation_edit)

        # Buttons
        btn_layout = QHBoxLayout()

        save_btn = QPushButton("Save Explanation")
        save_btn.setStyleSheet("""
            QPushButton {
                background-color: #3498DB;
                color: white;
                border: none;
                padding: 5px 15px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #2980B9;
            }
        """)
        save_btn.clicked.connect(self.save_explanation)
        btn_layout.addWidget(save_btn)

        extract_btn = QPushButton("Extract as Fact")
        extract_btn.setStyleSheet("""
            QPushButton {
                background-color: #2ECC71;
                color: white;
                border: none;
                padding: 5px 15px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #27AE60;
            }
        """)
        extract_btn.clicked.connect(self.extract_fact)
        btn_layout.addWidget(extract_btn)

        layout.addLayout(btn_layout)

    def save_explanation(self):
        explanation = self.explanation_edit.toPlainText()
        HighlightManager.update_explanation(self.highlight_id, explanation)
        self.explanation_saved.emit(self.highlight_id, explanation)

    def extract_fact(self):
        text = self.highlight_data.get('highlighted_text', '')
        category = self.highlight_data.get('category', 'highly_relevant')
        self.fact_extracted.emit(self.highlight_id, text, category)

    def on_delete(self):
        self.delete_requested.emit(self.highlight_id)

    def on_presentation_toggle(self, state):
        selected = state == Qt.Checked
        HighlightManager.toggle_presentation_selection(self.highlight_id, selected)
        self.presentation_toggled.emit(self.highlight_id, selected)

    def mousePressEvent(self, event):
        """Handle click to select this highlight"""
        super().mousePressEvent(event)
        self.highlight_selected.emit(self.highlight_id)

    def set_selected(self, selected: bool):
        """Update visual state for selection"""
        self.is_selected = selected
        category = self.highlight_data.get('category', 'highly_relevant')
        cat_info = HIGHLIGHT_CATEGORIES.get(category, HIGHLIGHT_CATEGORIES['highly_relevant'])
        color = cat_info['color']

        if selected:
            self.setStyleSheet(f"""
                HighlightCard {{
                    background-color: #3d4d3d;
                    border-left: 4px solid {color};
                    border: 2px solid #2ECC71;
                    border-radius: 4px;
                    margin: 5px;
                    padding: 10px;
                }}
            """)
        else:
            self.setStyleSheet(f"""
                HighlightCard {{
                    background-color: #2d2d2d;
                    border-left: 4px solid {color};
                    border-radius: 4px;
                    margin: 5px;
                    padding: 10px;
                }}
            """)


class SidePanel(QWidget):
    """Side panel for managing highlights and explanations"""

    data_changed = pyqtSignal()  # Emitted when any data is saved (for auto-update)
    highlight_selected = pyqtSignal(int)  # Emitted when a highlight card is clicked

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_paper_id = None
        self.current_highlight_id = None
        self.highlight_cards = {}
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)

        self.setStyleSheet("""
            QWidget {
                background-color: #252525;
            }
        """)

        # Title
        title = QLabel("Highlights & Notes")
        title.setStyleSheet("""
            color: #ffffff;
            font-size: 16px;
            font-weight: bold;
            padding: 10px 0;
        """)
        layout.addWidget(title)

        # Filter controls
        filter_layout = QHBoxLayout()

        filter_label = QLabel("Filter:")
        filter_label.setStyleSheet("color: #888888;")
        filter_layout.addWidget(filter_label)

        self.filter_combo = QComboBox()
        self.filter_combo.addItem("All Categories", "all")
        for key, value in HIGHLIGHT_CATEGORIES.items():
            self.filter_combo.addItem(value['name'], key)
        self.filter_combo.setStyleSheet("""
            QComboBox {
                background-color: #2d2d2d;
                color: #ffffff;
                border: 1px solid #3d3d3d;
                border-radius: 4px;
                padding: 5px;
            }
            QComboBox::drop-down {
                border: none;
            }
            QComboBox QAbstractItemView {
                background-color: #2d2d2d;
                color: #ffffff;
                selection-background-color: #3d3d3d;
            }
        """)
        self.filter_combo.currentIndexChanged.connect(self.filter_highlights)
        filter_layout.addWidget(self.filter_combo)

        filter_layout.addStretch()
        layout.addLayout(filter_layout)

        # Tabs
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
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
                background-color: #3d3d3d;
                color: #ffffff;
            }
        """)

        # Current Paper Tab
        self.current_tab = QWidget()
        current_layout = QVBoxLayout(self.current_tab)

        self.current_scroll = QScrollArea()
        self.current_scroll.setWidgetResizable(True)
        self.current_scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: #252525;
            }
        """)

        self.current_content = QWidget()
        self.current_content_layout = QVBoxLayout(self.current_content)
        self.current_content_layout.addStretch()
        self.current_scroll.setWidget(self.current_content)

        current_layout.addWidget(self.current_scroll)
        self.tabs.addTab(self.current_tab, "Current Paper")

        # All Highlights Tab
        self.all_tab = QWidget()
        all_layout = QVBoxLayout(self.all_tab)

        self.all_scroll = QScrollArea()
        self.all_scroll.setWidgetResizable(True)
        self.all_scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: #252525;
            }
        """)

        self.all_content = QWidget()
        self.all_content_layout = QVBoxLayout(self.all_content)
        self.all_content_layout.addStretch()
        self.all_scroll.setWidget(self.all_content)

        all_layout.addWidget(self.all_scroll)
        self.tabs.addTab(self.all_tab, "All Highlights")

        # Paper Info Tab
        self.paper_info_panel = PaperInfoPanel()
        self.paper_info_panel.info_saved.connect(self.on_data_changed)
        self.tabs.addTab(self.paper_info_panel, "Paper Info")

        layout.addWidget(self.tabs)

        # Instructions section
        instructions_frame = QFrame()
        instructions_frame.setStyleSheet("""
            QFrame {
                background-color: #2d3e2d;
                border: 1px solid #2ECC71;
                border-radius: 4px;
                padding: 10px;
            }
        """)
        instructions_layout = QVBoxLayout(instructions_frame)

        instructions_title = QLabel("How to Highlight")
        instructions_title.setStyleSheet("color: #2ECC71; font-weight: bold;")
        instructions_layout.addWidget(instructions_title)

        instructions_text = QLabel(
            "1. Select text on the PDF (click & drag)\n"
            "2. Choose category from toolbar dropdown\n"
            "3. Click 'Highlight Selection' or right-click"
        )
        instructions_text.setStyleSheet("color: #e0e0e0; font-size: 11px;")
        instructions_text.setWordWrap(True)
        instructions_layout.addWidget(instructions_text)

        layout.addWidget(instructions_frame)

        # Manual entry section (collapsed by default)
        manual_frame = QFrame()
        manual_frame.setStyleSheet("""
            QFrame {
                background-color: #2d2d2d;
                border-radius: 4px;
                padding: 10px;
            }
        """)
        manual_layout = QVBoxLayout(manual_frame)

        manual_title = QLabel("Manual Entry (Optional)")
        manual_title.setStyleSheet("color: #888888; font-weight: bold; font-size: 11px;")
        manual_layout.addWidget(manual_title)

        self.quick_text = QTextEdit()
        self.quick_text.setPlaceholderText("Paste text here if you can't select it from PDF...")
        self.quick_text.setMaximumHeight(50)
        self.quick_text.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                color: #e0e0e0;
                border: 1px solid #3d3d3d;
                border-radius: 4px;
                padding: 5px;
                font-size: 11px;
            }
        """)
        manual_layout.addWidget(self.quick_text)

        quick_btn_layout = QHBoxLayout()
        self.quick_category = QComboBox()
        for key, value in HIGHLIGHT_CATEGORIES.items():
            self.quick_category.addItem(value['name'], key)
        self.quick_category.setStyleSheet("""
            QComboBox {
                background-color: #1e1e1e;
                color: #ffffff;
                border: 1px solid #3d3d3d;
                border-radius: 4px;
                padding: 3px;
                font-size: 10px;
            }
        """)
        quick_btn_layout.addWidget(self.quick_category)

        quick_add_btn = QPushButton("Add")
        quick_add_btn.setStyleSheet("""
            QPushButton {
                background-color: #7f8c8d;
                color: white;
                border: none;
                padding: 5px 10px;
                border-radius: 4px;
                font-size: 10px;
            }
            QPushButton:hover {
                background-color: #95a5a6;
            }
        """)
        quick_add_btn.clicked.connect(self.quick_add_highlight)
        quick_btn_layout.addWidget(quick_add_btn)

        manual_layout.addLayout(quick_btn_layout)
        layout.addWidget(manual_frame)

    def set_paper(self, paper_id: int):
        """Set the current paper"""
        self.current_paper_id = paper_id
        self.load_highlights()
        self.paper_info_panel.set_paper(paper_id)

    def load_highlights(self):
        """Load highlights from database"""
        self.clear_current_highlights()

        if self.current_paper_id:
            highlights = HighlightManager.get_highlights_by_paper(self.current_paper_id)
            for h in highlights:
                self.add_highlight_card(h)

        self.load_all_highlights()

    def load_all_highlights(self):
        """Load all highlights across papers"""
        # Clear existing
        while self.all_content_layout.count() > 1:
            item = self.all_content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        highlights = HighlightManager.get_all_highlights()
        for h in highlights:
            card = HighlightCard(h)
            card.explanation_saved.connect(self.on_explanation_saved)
            card.fact_extracted.connect(self.on_fact_extracted)
            card.delete_requested.connect(self.on_delete_highlight)
            self.all_content_layout.insertWidget(
                self.all_content_layout.count() - 1, card
            )

    def clear_current_highlights(self):
        """Clear current paper highlights"""
        while self.current_content_layout.count() > 1:
            item = self.current_content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.highlight_cards = {}

    def add_highlight_card(self, highlight_data: dict):
        """Add a new highlight card"""
        card = HighlightCard(highlight_data)
        card.explanation_saved.connect(self.on_explanation_saved)
        card.fact_extracted.connect(self.on_fact_extracted)
        card.delete_requested.connect(self.on_delete_highlight)
        card.highlight_selected.connect(self.on_highlight_selected)

        self.highlight_cards[highlight_data['id']] = card
        self.current_content_layout.insertWidget(
            self.current_content_layout.count() - 1, card
        )

    def add_new_highlight(self, highlight_data: dict):
        """Add a newly created highlight"""
        self.add_highlight_card(highlight_data)
        self.load_all_highlights()

    def filter_highlights(self):
        """Filter displayed highlights by category"""
        category = self.filter_combo.currentData()

        for card_id, card in self.highlight_cards.items():
            if category == 'all':
                card.show()
            else:
                if card.highlight_data.get('category') == category:
                    card.show()
                else:
                    card.hide()

    def on_highlight_selected(self, highlight_id: int):
        """Handle highlight card selection"""
        # Deselect previous
        if self.current_highlight_id and self.current_highlight_id in self.highlight_cards:
            self.highlight_cards[self.current_highlight_id].set_selected(False)

        # Select new
        self.current_highlight_id = highlight_id
        if highlight_id in self.highlight_cards:
            self.highlight_cards[highlight_id].set_selected(True)

        # Emit signal for chat panel
        self.highlight_selected.emit(highlight_id)

    def on_explanation_saved(self, highlight_id: int, explanation: str):
        """Handle explanation saved"""
        QMessageBox.information(self, "Saved", "Explanation saved successfully!")
        self.on_data_changed()

    def on_fact_extracted(self, highlight_id: int, text: str, category: str):
        """Handle fact extraction"""
        # Get paper info
        paper_title = ""
        page_number = 0

        if highlight_id in self.highlight_cards:
            highlight = self.highlight_cards[highlight_id].highlight_data
            page_number = highlight.get('page_number', 0)
            if self.current_paper_id:
                paper = PaperManager.get_paper(self.current_paper_id)
                if paper:
                    paper_title = paper.get('title', '')

        FactManager.add_fact(
            highlight_id=highlight_id,
            fact_text=text,
            category=category,
            paper_title=paper_title,
            page_number=page_number
        )

        QMessageBox.information(self, "Fact Extracted",
                                "Fact has been extracted and saved to database!")
        self.on_data_changed()

    def on_delete_highlight(self, highlight_id: int):
        """Handle highlight deletion"""
        reply = QMessageBox.question(
            self, "Confirm Delete",
            "Are you sure you want to delete this highlight?",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            HighlightManager.delete_highlight(highlight_id)
            if highlight_id in self.highlight_cards:
                self.highlight_cards[highlight_id].deleteLater()
                del self.highlight_cards[highlight_id]
            self.load_all_highlights()
            self.on_data_changed()

    def quick_add_highlight(self):
        """Add a quick highlight from text input"""
        text = self.quick_text.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, "Empty Text", "Please enter some text to highlight.")
            return

        if not self.current_paper_id:
            QMessageBox.warning(self, "No Paper", "Please open a paper first.")
            return

        category = self.quick_category.currentData()

        highlight_id = HighlightManager.add_highlight(
            paper_id=self.current_paper_id,
            category=category,
            highlighted_text=text,
            page_number=0  # Manual entry, no specific page
        )

        highlight_data = {
            'id': highlight_id,
            'highlighted_text': text,
            'category': category,
            'page_number': 0,
            'explanation': ''
        }

        self.add_highlight_card(highlight_data)
        self.quick_text.clear()
        self.load_all_highlights()
        self.on_data_changed()

    def on_data_changed(self):
        """Emit data_changed signal when any data is modified"""
        self.data_changed.emit()
