"""
Database Review GUI for Research Paper Reader
Browse and manage all stored highlights, facts, and screenshots
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTableWidget, QTableWidgetItem,
    QPushButton, QTabWidget, QHeaderView, QLineEdit, QComboBox, QFrame,
    QSplitter, QTextEdit, QMessageBox, QFileDialog, QScrollArea, QGridLayout
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QPixmap, QColor, QFont

from database import (
    HIGHLIGHT_CATEGORIES, HighlightManager, FactManager,
    PaperManager, ScreenshotManager
)


class DatabaseViewer(QWidget):
    """Database review widget"""

    paper_selected = pyqtSignal(str)  # file_path

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.setStyleSheet("""
            QWidget {
                background-color: #1e1e1e;
                color: #e0e0e0;
            }
            QTableWidget {
                background-color: #252525;
                alternate-background-color: #2d2d2d;
                gridline-color: #3d3d3d;
                border: none;
            }
            QTableWidget::item {
                padding: 8px;
                border-bottom: 1px solid #3d3d3d;
            }
            QTableWidget::item:selected {
                background-color: #3498DB;
            }
            QHeaderView::section {
                background-color: #2d2d2d;
                color: #ffffff;
                padding: 10px;
                border: none;
                border-bottom: 2px solid #3498DB;
                font-weight: bold;
            }
            QLineEdit {
                background-color: #2d2d2d;
                color: #ffffff;
                border: 1px solid #3d3d3d;
                border-radius: 4px;
                padding: 8px;
            }
            QComboBox {
                background-color: #2d2d2d;
                color: #ffffff;
                border: 1px solid #3d3d3d;
                border-radius: 4px;
                padding: 8px;
            }
            QPushButton {
                background-color: #3498DB;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980B9;
            }
            QPushButton#deleteBtn {
                background-color: #E74C3C;
            }
            QPushButton#deleteBtn:hover {
                background-color: #C0392B;
            }
            QPushButton#exportBtn {
                background-color: #2ECC71;
            }
            QPushButton#exportBtn:hover {
                background-color: #27AE60;
            }
        """)

        # Header
        header = QHBoxLayout()
        title = QLabel("Database Browser")
        title.setStyleSheet("font-size: 20px; font-weight: bold; padding: 15px;")
        header.addWidget(title)
        header.addStretch()

        # Export button
        export_btn = QPushButton("Export All")
        export_btn.setObjectName("exportBtn")
        export_btn.clicked.connect(self.export_all)
        header.addWidget(export_btn)

        layout.addLayout(header)

        # Search bar
        search_layout = QHBoxLayout()
        search_layout.setContentsMargins(15, 0, 15, 15)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search facts, highlights, papers...")
        self.search_input.textChanged.connect(self.on_search)
        search_layout.addWidget(self.search_input)

        self.category_filter = QComboBox()
        self.category_filter.addItem("All Categories", "all")
        for key, value in HIGHLIGHT_CATEGORIES.items():
            self.category_filter.addItem(value['name'], key)
        self.category_filter.currentIndexChanged.connect(self.on_filter_changed)
        search_layout.addWidget(self.category_filter)

        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self.load_data)
        search_layout.addWidget(refresh_btn)

        layout.addLayout(search_layout)

        # Tabs
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #3d3d3d;
                background-color: #1e1e1e;
            }
            QTabBar::tab {
                background-color: #2d2d2d;
                color: #888888;
                padding: 12px 24px;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background-color: #3498DB;
                color: #ffffff;
            }
        """)

        # Papers tab
        self.papers_tab = self.create_papers_tab()
        self.tabs.addTab(self.papers_tab, "Papers")

        # Highlights tab
        self.highlights_tab = self.create_highlights_tab()
        self.tabs.addTab(self.highlights_tab, "Highlights")

        # Facts tab
        self.facts_tab = self.create_facts_tab()
        self.tabs.addTab(self.facts_tab, "Facts")

        # Screenshots tab
        self.screenshots_tab = self.create_screenshots_tab()
        self.tabs.addTab(self.screenshots_tab, "Screenshots")

        # Statistics tab
        self.stats_tab = self.create_stats_tab()
        self.tabs.addTab(self.stats_tab, "Statistics")

        layout.addWidget(self.tabs)

    def create_papers_tab(self):
        """Create papers table tab"""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        self.papers_table = QTableWidget()
        self.papers_table.setColumnCount(5)
        self.papers_table.setHorizontalHeaderLabels([
            "ID", "Title", "Authors", "Added Date", "Highlights"
        ])
        self.papers_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.papers_table.setAlternatingRowColors(True)
        self.papers_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.papers_table.doubleClicked.connect(self.on_paper_double_clicked)

        layout.addWidget(self.papers_table)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        open_btn = QPushButton("Open Selected Paper")
        open_btn.clicked.connect(self.open_selected_paper)
        btn_layout.addWidget(open_btn)

        delete_btn = QPushButton("Delete Paper")
        delete_btn.setObjectName("deleteBtn")
        delete_btn.clicked.connect(self.delete_selected_paper)
        btn_layout.addWidget(delete_btn)

        layout.addLayout(btn_layout)

        return widget

    def create_highlights_tab(self):
        """Create highlights table tab"""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        splitter = QSplitter(Qt.Vertical)

        # Highlights table
        self.highlights_table = QTableWidget()
        self.highlights_table.setColumnCount(6)
        self.highlights_table.setHorizontalHeaderLabels([
            "ID", "Category", "Text", "Page", "Paper", "Date"
        ])
        self.highlights_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.highlights_table.setAlternatingRowColors(True)
        self.highlights_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.highlights_table.itemSelectionChanged.connect(self.on_highlight_selected)

        splitter.addWidget(self.highlights_table)

        # Detail view
        detail_frame = QFrame()
        detail_frame.setStyleSheet("""
            QFrame {
                background-color: #252525;
                border-radius: 4px;
                padding: 10px;
            }
        """)
        detail_layout = QVBoxLayout(detail_frame)

        detail_title = QLabel("Highlight Details")
        detail_title.setStyleSheet("font-weight: bold; font-size: 14px;")
        detail_layout.addWidget(detail_title)

        self.highlight_detail = QTextEdit()
        self.highlight_detail.setReadOnly(True)
        self.highlight_detail.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                border: 1px solid #3d3d3d;
                border-radius: 4px;
            }
        """)
        detail_layout.addWidget(self.highlight_detail)

        splitter.addWidget(detail_frame)
        splitter.setSizes([400, 200])

        layout.addWidget(splitter)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        delete_btn = QPushButton("Delete Highlight")
        delete_btn.setObjectName("deleteBtn")
        delete_btn.clicked.connect(self.delete_selected_highlight)
        btn_layout.addWidget(delete_btn)

        layout.addLayout(btn_layout)

        return widget

    def create_facts_tab(self):
        """Create facts table tab"""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        self.facts_table = QTableWidget()
        self.facts_table.setColumnCount(6)
        self.facts_table.setHorizontalHeaderLabels([
            "ID", "Category", "Fact", "Paper", "Page", "Date"
        ])
        self.facts_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.facts_table.setAlternatingRowColors(True)
        self.facts_table.setSelectionBehavior(QTableWidget.SelectRows)

        layout.addWidget(self.facts_table)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        export_btn = QPushButton("Export Facts")
        export_btn.setObjectName("exportBtn")
        export_btn.clicked.connect(self.export_facts)
        btn_layout.addWidget(export_btn)

        delete_btn = QPushButton("Delete Fact")
        delete_btn.setObjectName("deleteBtn")
        delete_btn.clicked.connect(self.delete_selected_fact)
        btn_layout.addWidget(delete_btn)

        layout.addLayout(btn_layout)

        return widget

    def create_screenshots_tab(self):
        """Create screenshots gallery tab"""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; }")

        self.screenshots_widget = QWidget()
        self.screenshots_layout = QGridLayout(self.screenshots_widget)
        self.screenshots_layout.setSpacing(15)

        scroll.setWidget(self.screenshots_widget)
        layout.addWidget(scroll)

        return widget

    def create_stats_tab(self):
        """Create statistics tab"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(20, 20, 20, 20)

        # Stats cards
        stats_grid = QGridLayout()
        stats_grid.setSpacing(20)

        self.stat_cards = {}

        stats_data = [
            ("total_papers", "Total Papers", "#3498DB"),
            ("total_highlights", "Total Highlights", "#2ECC71"),
            ("total_facts", "Total Facts", "#9B59B6"),
            ("total_screenshots", "Screenshots", "#E74C3C"),
        ]

        for i, (key, label, color) in enumerate(stats_data):
            card = self.create_stat_card(label, "0", color)
            self.stat_cards[key] = card
            stats_grid.addWidget(card, 0, i)

        layout.addLayout(stats_grid)

        # Category breakdown
        breakdown_label = QLabel("Highlights by Category")
        breakdown_label.setStyleSheet("font-size: 16px; font-weight: bold; margin-top: 20px;")
        layout.addWidget(breakdown_label)

        self.category_stats = QWidget()
        self.category_stats_layout = QVBoxLayout(self.category_stats)
        layout.addWidget(self.category_stats)

        layout.addStretch()

        return widget

    def create_stat_card(self, label: str, value: str, color: str):
        """Create a statistics card"""
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background-color: #252525;
                border-left: 4px solid {color};
                border-radius: 4px;
                padding: 15px;
            }}
        """)
        card_layout = QVBoxLayout(card)

        value_label = QLabel(value)
        value_label.setStyleSheet(f"""
            font-size: 36px;
            font-weight: bold;
            color: {color};
        """)
        value_label.setObjectName("value")
        card_layout.addWidget(value_label)

        name_label = QLabel(label)
        name_label.setStyleSheet("color: #888888; font-size: 14px;")
        card_layout.addWidget(name_label)

        return card

    def load_data(self):
        """Load all data from database"""
        self.load_papers()
        self.load_highlights()
        self.load_facts()
        self.load_screenshots()
        self.load_stats()

    def load_papers(self):
        """Load papers into table"""
        papers = PaperManager.get_all_papers()
        self.papers_table.setRowCount(len(papers))

        for row, paper in enumerate(papers):
            self.papers_table.setItem(row, 0, QTableWidgetItem(str(paper['id'])))
            self.papers_table.setItem(row, 1, QTableWidgetItem(paper['title'] or ''))
            self.papers_table.setItem(row, 2, QTableWidgetItem(paper['authors'] or ''))
            self.papers_table.setItem(row, 3, QTableWidgetItem(paper['added_date'] or ''))

            # Count highlights
            highlights = HighlightManager.get_highlights_by_paper(paper['id'])
            self.papers_table.setItem(row, 4, QTableWidgetItem(str(len(highlights))))

            # Store file path
            self.papers_table.item(row, 0).setData(Qt.UserRole, paper['file_path'])

    def load_highlights(self, category: str = None):
        """Load highlights into table"""
        if category and category != 'all':
            highlights = HighlightManager.get_highlights_by_category(category)
        else:
            highlights = HighlightManager.get_all_highlights()

        self.highlights_table.setRowCount(len(highlights))

        for row, h in enumerate(highlights):
            self.highlights_table.setItem(row, 0, QTableWidgetItem(str(h['id'])))

            cat_info = HIGHLIGHT_CATEGORIES.get(h['category'], {})
            cat_item = QTableWidgetItem(cat_info.get('name', h['category']))
            cat_item.setBackground(QColor(cat_info.get('color', '#888888')))
            cat_item.setForeground(QColor('#000000'))
            self.highlights_table.setItem(row, 1, cat_item)

            text = h['highlighted_text'][:100] + '...' if len(h['highlighted_text']) > 100 else h['highlighted_text']
            self.highlights_table.setItem(row, 2, QTableWidgetItem(text))
            self.highlights_table.setItem(row, 3, QTableWidgetItem(str(h['page_number'] + 1)))
            self.highlights_table.setItem(row, 4, QTableWidgetItem(h.get('paper_title', '')))
            self.highlights_table.setItem(row, 5, QTableWidgetItem(h['created_date'] or ''))

            # Store full data
            self.highlights_table.item(row, 0).setData(Qt.UserRole, h)

    def load_facts(self, category: str = None):
        """Load facts into table"""
        if category and category != 'all':
            facts = FactManager.get_facts_by_category(category)
        else:
            facts = FactManager.get_all_facts()

        self.facts_table.setRowCount(len(facts))

        for row, f in enumerate(facts):
            self.facts_table.setItem(row, 0, QTableWidgetItem(str(f['id'])))

            cat_info = HIGHLIGHT_CATEGORIES.get(f['category'], {})
            cat_item = QTableWidgetItem(cat_info.get('name', f['category']))
            cat_item.setBackground(QColor(cat_info.get('color', '#888888')))
            cat_item.setForeground(QColor('#000000'))
            self.facts_table.setItem(row, 1, cat_item)

            text = f['fact_text'][:100] + '...' if len(f['fact_text']) > 100 else f['fact_text']
            self.facts_table.setItem(row, 2, QTableWidgetItem(text))
            self.facts_table.setItem(row, 3, QTableWidgetItem(f.get('paper_title', '')))
            self.facts_table.setItem(row, 4, QTableWidgetItem(str(f.get('page_number', 0) + 1)))
            self.facts_table.setItem(row, 5, QTableWidgetItem(f['created_date'] or ''))

            # Store full data
            self.facts_table.item(row, 0).setData(Qt.UserRole, f)

    def load_screenshots(self):
        """Load screenshots into gallery"""
        # Clear existing
        while self.screenshots_layout.count():
            item = self.screenshots_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        screenshots = ScreenshotManager.get_all_screenshots()

        for i, s in enumerate(screenshots):
            row = i // 3
            col = i % 3

            card = self.create_screenshot_card(s)
            self.screenshots_layout.addWidget(card, row, col)

    def create_screenshot_card(self, screenshot: dict):
        """Create a screenshot card widget"""
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background-color: #252525;
                border-radius: 4px;
                padding: 10px;
            }
        """)
        layout = QVBoxLayout(card)

        # Image
        img_label = QLabel()
        img_label.setFixedSize(250, 180)
        img_label.setStyleSheet("background-color: #1e1e1e; border-radius: 4px;")
        img_label.setAlignment(Qt.AlignCenter)

        try:
            pixmap = QPixmap(screenshot['image_path'])
            if not pixmap.isNull():
                scaled = pixmap.scaled(250, 180, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                img_label.setPixmap(scaled)
            else:
                img_label.setText("Image not found")
        except:
            img_label.setText("Error loading image")

        layout.addWidget(img_label)

        # Info
        info = QLabel(f"Page {screenshot.get('page_number', 0) + 1} - {screenshot.get('paper_title', 'Unknown')[:30]}")
        info.setStyleSheet("color: #888888; font-size: 11px;")
        layout.addWidget(info)

        return card

    def load_stats(self):
        """Load statistics"""
        papers = PaperManager.get_all_papers()
        highlights = HighlightManager.get_all_highlights()
        facts = FactManager.get_all_facts()
        screenshots = ScreenshotManager.get_all_screenshots()

        # Update stat cards
        self.stat_cards['total_papers'].findChild(QLabel, 'value').setText(str(len(papers)))
        self.stat_cards['total_highlights'].findChild(QLabel, 'value').setText(str(len(highlights)))
        self.stat_cards['total_facts'].findChild(QLabel, 'value').setText(str(len(facts)))
        self.stat_cards['total_screenshots'].findChild(QLabel, 'value').setText(str(len(screenshots)))

        # Category breakdown
        while self.category_stats_layout.count():
            item = self.category_stats_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        category_counts = {}
        for h in highlights:
            cat = h.get('category', 'unknown')
            category_counts[cat] = category_counts.get(cat, 0) + 1

        for cat, count in category_counts.items():
            cat_info = HIGHLIGHT_CATEGORIES.get(cat, {'name': cat, 'color': '#888888'})
            bar = self.create_category_bar(cat_info['name'], count, len(highlights), cat_info['color'])
            self.category_stats_layout.addWidget(bar)

    def create_category_bar(self, name: str, count: int, total: int, color: str):
        """Create a category progress bar"""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 5, 0, 5)

        name_label = QLabel(name)
        name_label.setFixedWidth(150)
        name_label.setStyleSheet("color: #e0e0e0;")
        layout.addWidget(name_label)

        bar_container = QFrame()
        bar_container.setFixedHeight(20)
        bar_container.setStyleSheet(f"""
            QFrame {{
                background-color: #2d2d2d;
                border-radius: 10px;
            }}
        """)

        percentage = (count / total * 100) if total > 0 else 0
        bar_fill = QFrame(bar_container)
        bar_fill.setGeometry(0, 0, int(percentage * 3), 20)
        bar_fill.setStyleSheet(f"""
            QFrame {{
                background-color: {color};
                border-radius: 10px;
            }}
        """)

        layout.addWidget(bar_container)

        count_label = QLabel(f"{count}")
        count_label.setFixedWidth(50)
        count_label.setStyleSheet(f"color: {color}; font-weight: bold;")
        layout.addWidget(count_label)

        return widget

    def on_search(self, text: str):
        """Handle search input"""
        if not text:
            self.load_highlights()
            self.load_facts()
            return

        # Search facts
        facts = FactManager.search_facts(text)
        self.facts_table.setRowCount(len(facts))
        for row, f in enumerate(facts):
            self.facts_table.setItem(row, 0, QTableWidgetItem(str(f['id'])))
            self.facts_table.setItem(row, 1, QTableWidgetItem(f['category']))
            self.facts_table.setItem(row, 2, QTableWidgetItem(f['fact_text'][:100]))
            self.facts_table.setItem(row, 3, QTableWidgetItem(f.get('paper_title', '')))
            self.facts_table.setItem(row, 4, QTableWidgetItem(str(f.get('page_number', 0))))
            self.facts_table.setItem(row, 5, QTableWidgetItem(f['created_date'] or ''))

    def on_filter_changed(self):
        """Handle category filter change"""
        category = self.category_filter.currentData()
        self.load_highlights(category)
        self.load_facts(category)

    def on_highlight_selected(self):
        """Handle highlight selection"""
        row = self.highlights_table.currentRow()
        if row >= 0:
            h = self.highlights_table.item(row, 0).data(Qt.UserRole)
            if h:
                detail_text = f"""
<h3>Highlight Details</h3>
<p><b>Category:</b> {HIGHLIGHT_CATEGORIES.get(h['category'], {}).get('name', h['category'])}</p>
<p><b>Paper:</b> {h.get('paper_title', 'Unknown')}</p>
<p><b>Page:</b> {h['page_number'] + 1}</p>
<p><b>Date:</b> {h.get('created_date', 'Unknown')}</p>
<hr>
<p><b>Highlighted Text:</b></p>
<p>{h['highlighted_text']}</p>
<hr>
<p><b>Explanation:</b></p>
<p>{h.get('explanation', 'No explanation added')}</p>
                """
                self.highlight_detail.setHtml(detail_text)

    def on_paper_double_clicked(self, index):
        """Handle double click on paper"""
        row = index.row()
        file_path = self.papers_table.item(row, 0).data(Qt.UserRole)
        if file_path:
            self.paper_selected.emit(file_path)

    def open_selected_paper(self):
        """Open selected paper in viewer"""
        row = self.papers_table.currentRow()
        if row >= 0:
            file_path = self.papers_table.item(row, 0).data(Qt.UserRole)
            if file_path:
                self.paper_selected.emit(file_path)

    def delete_selected_paper(self):
        """Delete selected paper"""
        row = self.papers_table.currentRow()
        if row >= 0:
            paper_id = int(self.papers_table.item(row, 0).text())
            reply = QMessageBox.question(
                self, "Confirm Delete",
                "Delete this paper and all its highlights?",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                PaperManager.delete_paper(paper_id)
                self.load_data()

    def delete_selected_highlight(self):
        """Delete selected highlight"""
        row = self.highlights_table.currentRow()
        if row >= 0:
            highlight_id = int(self.highlights_table.item(row, 0).text())
            reply = QMessageBox.question(
                self, "Confirm Delete",
                "Delete this highlight?",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                HighlightManager.delete_highlight(highlight_id)
                self.load_data()

    def delete_selected_fact(self):
        """Delete selected fact"""
        row = self.facts_table.currentRow()
        if row >= 0:
            fact_id = int(self.facts_table.item(row, 0).text())
            reply = QMessageBox.question(
                self, "Confirm Delete",
                "Delete this fact?",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                FactManager.delete_fact(fact_id)
                self.load_data()

    def export_facts(self):
        """Export facts to file"""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Facts", "", "CSV Files (*.csv);;JSON Files (*.json)"
        )

        if file_path:
            facts = FactManager.get_all_facts()

            if file_path.endswith('.json'):
                import json
                with open(file_path, 'w') as f:
                    json.dump(facts, f, indent=2, default=str)
            else:
                import csv
                with open(file_path, 'w', newline='') as f:
                    writer = csv.DictWriter(f, fieldnames=facts[0].keys() if facts else [])
                    writer.writeheader()
                    writer.writerows(facts)

            QMessageBox.information(self, "Export Complete", f"Facts exported to {file_path}")

    def export_all(self):
        """Export all data"""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export All Data", "", "JSON Files (*.json)"
        )

        if file_path:
            import json
            data = {
                'papers': PaperManager.get_all_papers(),
                'highlights': HighlightManager.get_all_highlights(),
                'facts': FactManager.get_all_facts(),
                'screenshots': ScreenshotManager.get_all_screenshots()
            }

            with open(file_path, 'w') as f:
                json.dump(data, f, indent=2, default=str)

            QMessageBox.information(self, "Export Complete", f"All data exported to {file_path}")
