"""
Research Paper Reader - Main Application
A tool for reading research papers with highlighting and note-taking capabilities
"""

import sys
import os
import random
from datetime import datetime

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QSplitter, QStackedWidget, QLabel, QPushButton, QFrame,
    QMessageBox, QStatusBar, QToolBar, QAction, QActionGroup,
    QShortcut
)
from PyQt5.QtCore import Qt, QSize, QTimer
from PyQt5.QtGui import QIcon, QKeySequence, QFont, QPalette, QColor

# Add src directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pdf_viewer import PDFViewer
from side_panel import SidePanel
from database_viewer import DatabaseViewer
from screenshot_manager import ScreenshotDialog, ScreenshotGallery, ScreenshotViewer
from presentation_generator import PresentationGenerator
from chat_panel import ChatPanel
from latex_summary import LaTeXSummaryGenerator, SUMMARY_PDF, update_summary
from database import HighlightManager, PaperManager

# User name for greetings
USER_NAME = "Sithija"


def get_greeting():
    """Generate a time-appropriate greeting"""
    hour = datetime.now().hour
    greetings = []

    if 5 <= hour < 12:
        greetings = [
            f"Good morning, {USER_NAME}!",
            f"Rise and shine, {USER_NAME}!",
            f"Hello, {USER_NAME}! Ready for some research?",
            f"Morning, {USER_NAME}! Let's dive into some papers!",
        ]
    elif 12 <= hour < 17:
        greetings = [
            f"Good afternoon, {USER_NAME}!",
            f"Hello, {USER_NAME}!",
            f"Hey there, {USER_NAME}!",
            f"Afternoon, {USER_NAME}! Time for research!",
        ]
    elif 17 <= hour < 21:
        greetings = [
            f"Good evening, {USER_NAME}!",
            f"Hello, {USER_NAME}!",
            f"Evening, {USER_NAME}! Ready to explore some papers?",
            f"Hey, {USER_NAME}! Let's continue the research!",
        ]
    else:
        greetings = [
            f"Hello, {USER_NAME}! Working late?",
            f"Hey, {USER_NAME}! Night owl mode activated!",
            f"Hello, {USER_NAME}!",
            f"Greetings, {USER_NAME}! Burning the midnight oil?",
        ]

    return random.choice(greetings)


# Dark theme stylesheet
DARK_THEME = """
    QMainWindow {
        background-color: #1a1a1a;
    }
    QWidget {
        background-color: #1a1a1a;
        color: #e0e0e0;
        font-family: 'Segoe UI', 'Ubuntu', sans-serif;
    }
    QMenuBar {
        background-color: #2d2d2d;
        color: #e0e0e0;
        padding: 5px;
    }
    QMenuBar::item {
        padding: 5px 10px;
        border-radius: 4px;
    }
    QMenuBar::item:selected {
        background-color: #3d3d3d;
    }
    QMenu {
        background-color: #2d2d2d;
        color: #e0e0e0;
        border: 1px solid #3d3d3d;
    }
    QMenu::item:selected {
        background-color: #3498DB;
    }
    QToolBar {
        background-color: #2d2d2d;
        border: none;
        spacing: 5px;
        padding: 5px;
    }
    QToolButton {
        background-color: transparent;
        color: #e0e0e0;
        border: none;
        padding: 8px 16px;
        border-radius: 4px;
        font-weight: bold;
    }
    QToolButton:hover {
        background-color: #3d3d3d;
    }
    QToolButton:checked {
        background-color: #3498DB;
        color: white;
    }
    QStatusBar {
        background-color: #2d2d2d;
        color: #888888;
    }
    QSplitter::handle {
        background-color: #3d3d3d;
        width: 2px;
    }
    QScrollBar:vertical {
        background-color: #2d2d2d;
        width: 12px;
        margin: 0;
    }
    QScrollBar::handle:vertical {
        background-color: #4d4d4d;
        min-height: 30px;
        border-radius: 6px;
    }
    QScrollBar::handle:vertical:hover {
        background-color: #5d5d5d;
    }
    QScrollBar:horizontal {
        background-color: #2d2d2d;
        height: 12px;
        margin: 0;
    }
    QScrollBar::handle:horizontal {
        background-color: #4d4d4d;
        min-width: 30px;
        border-radius: 6px;
    }
    QScrollBar::add-line, QScrollBar::sub-line {
        height: 0;
        width: 0;
    }
    QMessageBox {
        background-color: #2d2d2d;
    }
    QMessageBox QLabel {
        color: #e0e0e0;
    }
    QMessageBox QPushButton {
        background-color: #3498DB;
        color: white;
        border: none;
        padding: 8px 20px;
        border-radius: 4px;
        min-width: 80px;
    }
    QMessageBox QPushButton:hover {
        background-color: #2980B9;
    }
"""


class GreetingBanner(QFrame):
    """Greeting banner shown at the top"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()

    def setup_ui(self):
        self.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #3498DB, stop:1 #9B59B6);
                border-radius: 8px;
                margin: 10px;
            }
        """)
        self.setFixedHeight(60)

        layout = QHBoxLayout(self)

        greeting = get_greeting()
        greeting_label = QLabel(greeting)
        greeting_label.setStyleSheet("""
            color: white;
            font-size: 18px;
            font-weight: bold;
            padding: 10px;
            background: transparent;
        """)
        layout.addWidget(greeting_label)

        layout.addStretch()

        # Date and time
        now = datetime.now()
        date_str = now.strftime("%A, %B %d, %Y")
        date_label = QLabel(date_str)
        date_label.setStyleSheet("""
            color: rgba(255, 255, 255, 0.8);
            font-size: 14px;
            padding: 10px;
            background: transparent;
        """)
        layout.addWidget(date_label)


class NavigationBar(QToolBar):
    """Navigation toolbar"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMovable(False)
        self.setIconSize(QSize(24, 24))

        self.action_group = QActionGroup(self)
        self.action_group.setExclusive(True)

    def add_nav_button(self, text: str, callback, checked=False):
        """Add a navigation button"""
        action = QAction(text, self)
        action.setCheckable(True)
        action.setChecked(checked)
        action.triggered.connect(callback)
        self.action_group.addAction(action)
        self.addAction(action)
        return action


class MainWindow(QMainWindow):
    """Main application window"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Research Paper Reader")
        self.setMinimumSize(1400, 900)

        self.setup_ui()
        self.setup_shortcuts()
        self.show_greeting_message()

    def setup_ui(self):
        # Central widget
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Greeting banner
        self.greeting_banner = GreetingBanner()
        main_layout.addWidget(self.greeting_banner)

        # Navigation bar
        self.nav_bar = NavigationBar()
        self.nav_bar.add_nav_button("PDF Reader", lambda: self.switch_view(0), checked=True)
        self.nav_bar.add_nav_button("Database Browser", lambda: self.switch_view(1))
        self.nav_bar.add_nav_button("Screenshots", lambda: self.switch_view(2))
        self.nav_bar.add_nav_button("Presentations", lambda: self.switch_view(3))
        self.nav_bar.add_nav_button("Summary", lambda: self.generate_and_view_summary())

        # Add toggle button for chat panel (not part of action group)
        self.nav_bar.addSeparator()
        self.chat_toggle_action = QAction("Toggle Chat", self.nav_bar)
        self.chat_toggle_action.setCheckable(True)
        self.chat_toggle_action.setChecked(True)
        self.chat_toggle_action.triggered.connect(self.toggle_chat_panel)
        self.nav_bar.addAction(self.chat_toggle_action)

        main_layout.addWidget(self.nav_bar)

        # Stacked widget for different views
        self.stack = QStackedWidget()
        main_layout.addWidget(self.stack)

        # View 1: PDF Reader with Side Panel and Chat (50/50 split)
        reader_widget = QWidget()
        reader_layout = QVBoxLayout(reader_widget)
        reader_layout.setContentsMargins(0, 0, 0, 0)

        self.main_splitter = QSplitter(Qt.Horizontal)
        self.main_splitter.setHandleWidth(4)
        self.main_splitter.setStyleSheet("""
            QSplitter::handle {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #1e293b, stop:0.5 #334155, stop:1 #1e293b);
            }
            QSplitter::handle:hover {
                background: #3b82f6;
            }
        """)

        # Left panel: PDF Viewer
        self.pdf_viewer = PDFViewer()
        self.pdf_viewer.highlight_created.connect(self.on_highlight_created)
        self.pdf_viewer.text_selected.connect(self.on_text_selected)
        self.pdf_viewer.file_opened.connect(self.on_file_opened)
        self.pdf_viewer.screenshot_captured.connect(self.on_screenshot_captured)
        self.main_splitter.addWidget(self.pdf_viewer)

        # Right panel: Side Panel on top, Chat Panel below (collapsible)
        self.right_splitter = QSplitter(Qt.Vertical)
        self.right_splitter.setHandleWidth(3)
        self.right_splitter.setStyleSheet("""
            QSplitter::handle {
                background: #334155;
            }
            QSplitter::handle:hover {
                background: #3b82f6;
            }
        """)

        # Side Panel (Highlights & Notes) - compact
        self.side_panel = SidePanel()
        self.side_panel.data_changed.connect(self.on_database_changed)
        self.side_panel.highlight_selected.connect(self.on_highlight_selected)
        self.right_splitter.addWidget(self.side_panel)

        # Chat Panel - takes more space
        self.chat_panel = ChatPanel()
        self.chat_panel.explanation_saved.connect(self.on_explanation_saved)
        self.chat_panel.collapsed_changed.connect(self.on_chat_collapsed)
        self.chat_panel.paper_selected.connect(self.on_chat_paper_selected)
        self.right_splitter.addWidget(self.chat_panel)

        # Give chat panel more space (40% highlights, 60% chat)
        self.right_splitter.setSizes([300, 500])
        self.main_splitter.addWidget(self.right_splitter)

        # 50/50 split between PDF and right panel
        self.main_splitter.setSizes([700, 700])
        reader_layout.addWidget(self.main_splitter)

        self.stack.addWidget(reader_widget)

        # View 2: Database Browser
        self.db_viewer = DatabaseViewer()
        self.db_viewer.paper_selected.connect(self.open_paper_from_db)
        self.stack.addWidget(self.db_viewer)

        # View 3: Screenshot Gallery
        self.screenshot_gallery = ScreenshotGallery()
        self.screenshot_gallery.screenshot_clicked.connect(self.view_screenshot)
        self.stack.addWidget(self.screenshot_gallery)

        # View 4: Presentation Generator
        self.presentation_generator = PresentationGenerator()
        self.stack.addWidget(self.presentation_generator)

        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")

        # Connect screenshot button
        self.pdf_viewer.toolbar.actions()[-1].triggered.disconnect()
        self.pdf_viewer.toolbar.actions()[-1].triggered.connect(self.capture_screenshot)

    def setup_shortcuts(self):
        """Setup keyboard shortcuts"""
        # Open file
        QShortcut(QKeySequence("Ctrl+O"), self, self.pdf_viewer.open_file)

        # Navigate pages
        QShortcut(QKeySequence("Right"), self, self.pdf_viewer.next_page)
        QShortcut(QKeySequence("Left"), self, self.pdf_viewer.prev_page)

        # Zoom
        QShortcut(QKeySequence("Ctrl++"), self, self.pdf_viewer.zoom_in)
        QShortcut(QKeySequence("Ctrl+-"), self, self.pdf_viewer.zoom_out)

        # Switch views
        QShortcut(QKeySequence("Ctrl+1"), self, lambda: self.switch_view(0))
        QShortcut(QKeySequence("Ctrl+2"), self, lambda: self.switch_view(1))
        QShortcut(QKeySequence("Ctrl+3"), self, lambda: self.switch_view(2))
        QShortcut(QKeySequence("Ctrl+4"), self, lambda: self.switch_view(3))

        # Toggle chat panel
        QShortcut(QKeySequence("Ctrl+Shift+C"), self, self.toggle_chat_panel)

    def switch_view(self, index: int):
        """Switch between views"""
        self.stack.setCurrentIndex(index)

        if index == 1:
            self.db_viewer.load_data()
        elif index == 2:
            paper_id = self.pdf_viewer.paper_id if self.pdf_viewer.paper_id else None
            self.screenshot_gallery.load_screenshots(paper_id)
        elif index == 3:
            self.presentation_generator.load_items()

    def toggle_chat_panel(self):
        """Toggle chat panel collapse state"""
        self.chat_panel.toggle_collapse()

    def on_chat_collapsed(self, collapsed: bool):
        """Handle chat panel collapse state change"""
        self.chat_toggle_action.setChecked(not collapsed)
        if collapsed:
            self.status_bar.showMessage("Chat panel collapsed (Ctrl+Shift+C to expand)", 2000)
        else:
            self.status_bar.showMessage("Chat panel expanded", 2000)

    def on_explanation_saved(self, save_type: str, content: str):
        """Handle explanation saved from chat panel"""
        self.on_database_changed()
        self.side_panel.load_highlights()  # Refresh highlights to show new explanation

    def on_highlight_selected(self, highlight_id: int):
        """Handle highlight selection from side panel"""
        self.chat_panel.set_current_highlight(highlight_id)
        self.status_bar.showMessage(f"Highlight #{highlight_id} selected - Chat responses can be saved to it", 3000)

    def on_highlight_created(self, highlight_data: dict):
        """Handle new highlight created"""
        self.side_panel.add_new_highlight(highlight_data)
        self.status_bar.showMessage(f"Highlight created: {highlight_data['category']}", 3000)
        self.on_database_changed()

    def on_text_selected(self, text: str, page_num: int, rect: tuple):
        """Handle text selection"""
        if text:
            preview = text[:50] + '...' if len(text) > 50 else text
            preview = preview.replace('\n', ' ')
            self.status_bar.showMessage(
                f"Selected: \"{preview}\" - Click 'Highlight Selection' or right-click for options",
                5000
            )
        else:
            self.status_bar.showMessage(
                "Selection made but no text found - try selecting a different area",
                3000
            )

    def on_file_opened(self, file_path: str):
        """Handle file opened event"""
        self.side_panel.set_paper(self.pdf_viewer.paper_id)
        self.chat_panel.set_paper(self.pdf_viewer.paper_id)
        # Also set the PDF path for text extraction
        self.chat_panel.set_pdf_path(file_path)
        self.status_bar.showMessage(f"Opened: {file_path.split('/')[-1]}", 3000)

    def on_chat_paper_selected(self, paper_id: int):
        """Handle paper selection from chat panel dropdown"""
        paper = PaperManager.get_paper(paper_id)
        if paper and paper.get('file_path'):
            file_path = paper.get('file_path')
            if os.path.exists(file_path):
                self.pdf_viewer.open_file(file_path)
                self.switch_view(0)
                self.status_bar.showMessage(f"Opened paper from chat: {paper.get('title', 'Unknown')[:50]}", 3000)
            else:
                QMessageBox.warning(self, "File Not Found",
                    f"The PDF file was not found:\n{file_path}")
        else:
            QMessageBox.warning(self, "No File",
                "This paper has no associated PDF file.")

    def open_paper_from_db(self, file_path: str):
        """Open a paper from database browser"""
        if self.pdf_viewer.open_file(file_path):
            self.switch_view(0)

    def capture_screenshot(self):
        """Capture screenshot - uses current selection if exists, otherwise full page"""
        if not self.pdf_viewer.doc or not self.pdf_viewer.paper_id:
            QMessageBox.warning(self, "No PDF", "Please open a PDF first.")
            return

        # Check if there's a current selection
        current_rect = self.pdf_viewer.page_label_widget.current_rect
        if current_rect.width() > 5 and current_rect.height() > 5:
            # Capture selection
            pixmap = self.pdf_viewer.page_label_widget.pixmap()
            if pixmap:
                cropped = pixmap.copy(current_rect)
                dialog = ScreenshotDialog(
                    cropped,
                    self.pdf_viewer.paper_id,
                    self.pdf_viewer.current_page,
                    self
                )
                if dialog.exec_():
                    self.status_bar.showMessage(f"Screenshot saved: {dialog.saved_path}", 3000)
                    self.screenshot_gallery.load_screenshots()
                    self.on_database_changed()
        else:
            # No selection - show instruction
            self.status_bar.showMessage("Draw a selection on the PDF first, then click Screenshot to capture that area", 5000)

    def on_screenshot_captured(self, pixmap, paper_id, page_number):
        """Handle cropped screenshot from selection"""
        if pixmap and paper_id:
            dialog = ScreenshotDialog(
                pixmap,
                paper_id,
                page_number,
                self
            )
            if dialog.exec_():
                self.status_bar.showMessage(f"Screenshot saved: {dialog.saved_path}", 3000)
                self.screenshot_gallery.load_screenshots()
                self.on_database_changed()

    def view_screenshot(self, image_path: str):
        """View a screenshot in full size"""
        viewer = ScreenshotViewer(image_path, self)
        viewer.exec_()

    def on_database_changed(self):
        """Handle database changes - auto-update LaTeX summary"""
        try:
            generator = LaTeXSummaryGenerator()
            generator.save_and_compile()
            self.status_bar.showMessage("LaTeX summary updated", 2000)
        except Exception as e:
            print(f"Auto-update LaTeX failed: {e}")

    def generate_and_view_summary(self):
        """Generate LaTeX summary and view it in PDF reader"""
        self.status_bar.showMessage("Generating LaTeX summary...", 0)
        QApplication.processEvents()

        try:
            generator = LaTeXSummaryGenerator()
            pdf_path = generator.save_and_compile()

            if pdf_path and os.path.exists(pdf_path):
                # Open the generated PDF in our viewer
                if self.pdf_viewer.open_file(pdf_path):
                    self.switch_view(0)
                    self.status_bar.showMessage(f"Summary generated: {pdf_path}", 5000)
                else:
                    QMessageBox.warning(
                        self, "Warning",
                        f"PDF generated at {pdf_path} but failed to open in viewer."
                    )
            else:
                # PDF compilation failed, show .tex location
                tex_path = generator.get_tex_path()
                QMessageBox.information(
                    self, "LaTeX Generated",
                    f"LaTeX file generated at:\n{tex_path}\n\n"
                    f"PDF compilation failed. Make sure pdflatex is installed.\n"
                    f"You can compile manually with:\n"
                    f"pdflatex {tex_path}"
                )
                self.status_bar.showMessage(f"LaTeX saved: {tex_path}", 5000)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to generate summary: {str(e)}")
            self.status_bar.showMessage("Summary generation failed", 3000)

    def show_greeting_message(self):
        """Show initial greeting in status bar"""
        greeting = get_greeting()
        self.status_bar.showMessage(greeting, 5000)

    def closeEvent(self, event):
        """Handle window close"""
        reply = QMessageBox.question(
            self, "Exit",
            "Are you sure you want to exit?",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            event.accept()
        else:
            event.ignore()


def main():
    """Main entry point"""
    app = QApplication(sys.argv)
    app.setStyle('Fusion')

    # Apply dark theme
    app.setStyleSheet(DARK_THEME)

    # Set dark palette
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(26, 26, 26))
    palette.setColor(QPalette.WindowText, QColor(224, 224, 224))
    palette.setColor(QPalette.Base, QColor(37, 37, 37))
    palette.setColor(QPalette.AlternateBase, QColor(45, 45, 45))
    palette.setColor(QPalette.ToolTipBase, QColor(45, 45, 45))
    palette.setColor(QPalette.ToolTipText, QColor(224, 224, 224))
    palette.setColor(QPalette.Text, QColor(224, 224, 224))
    palette.setColor(QPalette.Button, QColor(45, 45, 45))
    palette.setColor(QPalette.ButtonText, QColor(224, 224, 224))
    palette.setColor(QPalette.BrightText, QColor(255, 255, 255))
    palette.setColor(QPalette.Link, QColor(52, 152, 219))
    palette.setColor(QPalette.Highlight, QColor(52, 152, 219))
    palette.setColor(QPalette.HighlightedText, QColor(255, 255, 255))
    app.setPalette(palette)

    window = MainWindow()
    window.show()

    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
