"""
Chat Panel for interacting with Claude about research papers
Enhanced version with markdown support, better rendering, and direct paper access
"""

import os
import re
import subprocess
from datetime import datetime
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit,
    QPushButton, QScrollArea, QFrame, QMessageBox,
    QComboBox, QApplication, QSizePolicy, QMenu, QAction,
    QTextBrowser, QSplitter, QToolButton, QGroupBox
)
from PyQt5.QtCore import Qt, pyqtSignal, QThread, QObject, QSize
from PyQt5.QtGui import QFont, QTextCursor, QCursor, QIcon, QColor

from database import PaperManager, HighlightManager, ScreenshotManager

# PDF text extraction
try:
    import fitz  # PyMuPDF
    HAS_FITZ = True
except ImportError:
    HAS_FITZ = False


class ChatWorker(QObject):
    """Worker thread for Claude CLI calls"""
    response_ready = pyqtSignal(str)
    error_occurred = pyqtSignal(str)
    finished = pyqtSignal()

    def __init__(self, prompt, system_prompt):
        super().__init__()
        self.prompt = prompt
        self.system_prompt = system_prompt

    def run(self):
        try:
            full_prompt = f"{self.system_prompt}\n\n---\n\nUser: {self.prompt}"

            result = subprocess.run(
                ['claude', '-p', full_prompt],
                capture_output=True,
                text=True,
                timeout=180
            )

            if result.returncode == 0:
                response_text = result.stdout.strip()
                if response_text:
                    self.response_ready.emit(response_text)
                else:
                    self.error_occurred.emit("Empty response from Claude CLI")
            else:
                error_msg = result.stderr.strip() if result.stderr else "Unknown error"
                self.error_occurred.emit(f"Claude CLI error: {error_msg}")

        except FileNotFoundError:
            self.error_occurred.emit("Claude CLI not found.")
        except subprocess.TimeoutExpired:
            self.error_occurred.emit("Request timed out after 180 seconds")
        except Exception as e:
            self.error_occurred.emit(str(e))
        finally:
            self.finished.emit()


def markdown_to_html(text):
    """Convert markdown-like text to HTML for display"""
    # Escape HTML special characters first
    text = text.replace('&', '&amp;')
    text = text.replace('<', '&lt;')
    text = text.replace('>', '&gt;')

    # Code blocks with syntax highlighting style
    def replace_code_block(match):
        lang = match.group(1) or ''
        code = match.group(2)
        return f'<pre style="background-color: #1a1a2e; padding: 12px; border-radius: 6px; overflow-x: auto; font-family: \'JetBrains Mono\', \'Fira Code\', monospace; font-size: 12px; color: #a8d8a8; border: 1px solid #3d3d5c;">{code}</pre>'

    text = re.sub(r'```(\w*)\n(.*?)```', replace_code_block, text, flags=re.DOTALL)

    # Inline code
    text = re.sub(r'`([^`]+)`', r'<code style="background-color: #2d2d4d; padding: 2px 6px; border-radius: 4px; font-family: monospace; color: #f8b500;">\1</code>', text)

    # LaTeX math blocks (display)
    text = re.sub(r'\$\$(.*?)\$\$', r'<div style="background-color: #1e1e3e; padding: 10px; margin: 8px 0; border-radius: 6px; font-family: serif; font-style: italic; text-align: center; color: #88c8ff; border: 1px solid #4a4a7a;">\1</div>', text, flags=re.DOTALL)

    # Inline math
    text = re.sub(r'\$([^\$]+)\$', r'<span style="font-family: serif; font-style: italic; color: #88c8ff;">\1</span>', text)

    # Headers
    text = re.sub(r'^### (.+)$', r'<h4 style="color: #f39c12; margin: 12px 0 6px 0; font-size: 14px;">\1</h4>', text, flags=re.MULTILINE)
    text = re.sub(r'^## (.+)$', r'<h3 style="color: #e74c3c; margin: 14px 0 8px 0; font-size: 15px;">\1</h3>', text, flags=re.MULTILINE)
    text = re.sub(r'^# (.+)$', r'<h2 style="color: #3498db; margin: 16px 0 10px 0; font-size: 17px;">\1</h2>', text, flags=re.MULTILINE)

    # Bold and italic
    text = re.sub(r'\*\*\*(.+?)\*\*\*', r'<b><i>\1</i></b>', text)
    text = re.sub(r'\*\*(.+?)\*\*', r'<b style="color: #ffffff;">\1</b>', text)
    text = re.sub(r'\*(.+?)\*', r'<i>\1</i>', text)

    # Bullet points
    text = re.sub(r'^[\-\*] (.+)$', r'<div style="margin-left: 16px; margin-bottom: 4px;">• \1</div>', text, flags=re.MULTILINE)

    # Numbered lists
    text = re.sub(r'^(\d+)\. (.+)$', r'<div style="margin-left: 16px; margin-bottom: 4px;">\1. \2</div>', text, flags=re.MULTILINE)

    # Blockquotes
    text = re.sub(r'^> (.+)$', r'<blockquote style="border-left: 3px solid #9b59b6; margin: 8px 0; padding-left: 12px; color: #bdc3c7; font-style: italic;">\1</blockquote>', text, flags=re.MULTILINE)

    # Horizontal rules
    text = re.sub(r'^---+$', r'<hr style="border: none; border-top: 1px solid #4a4a6a; margin: 12px 0;">', text, flags=re.MULTILINE)

    # Line breaks (preserve paragraph structure)
    text = text.replace('\n\n', '</p><p style="margin: 8px 0;">')
    text = text.replace('\n', '<br>')

    return f'<p style="margin: 8px 0;">{text}</p>'


class ChatMessage(QFrame):
    """Widget for displaying a chat message with rich formatting"""

    save_to_highlight = pyqtSignal(str)
    save_to_screenshot = pyqtSignal(str)

    def __init__(self, role: str, content: str, parent=None):
        super().__init__(parent)
        self.role = role
        self.content = content
        self.setup_ui()

    def setup_ui(self):
        if self.role == 'user':
            bg_color = '#1a3d1a'
            border_color = '#2ECC71'
            header_color = '#4ade80'
            label_text = 'You'
        else:
            bg_color = '#1a2d3d'
            border_color = '#3498DB'
            header_color = '#60a5fa'
            label_text = 'Claude'

        self.setStyleSheet(f"""
            QFrame {{
                background-color: {bg_color};
                border-left: 4px solid {border_color};
                border-radius: 8px;
                margin: 6px 4px;
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(8)

        # Header
        header_layout = QHBoxLayout()
        header_layout.setSpacing(10)

        header = QLabel(label_text)
        header.setStyleSheet(f"""
            color: {header_color};
            font-weight: bold;
            font-size: 13px;
            background: transparent;
        """)
        header_layout.addWidget(header)

        timestamp = QLabel(datetime.now().strftime("%H:%M"))
        timestamp.setStyleSheet("color: #6b7280; font-size: 11px; background: transparent;")
        header_layout.addWidget(timestamp)

        header_layout.addStretch()

        # Action buttons for assistant messages
        if self.role == 'assistant':
            copy_btn = QPushButton("Copy")
            copy_btn.setFixedHeight(24)
            copy_btn.setStyleSheet("""
                QPushButton {
                    background-color: #374151;
                    color: #d1d5db;
                    border: none;
                    border-radius: 4px;
                    padding: 4px 10px;
                    font-size: 11px;
                }
                QPushButton:hover {
                    background-color: #4b5563;
                }
            """)
            copy_btn.clicked.connect(self.copy_content)
            header_layout.addWidget(copy_btn)

            save_btn = QPushButton("Save to DB")
            save_btn.setFixedHeight(24)
            save_btn.setStyleSheet("""
                QPushButton {
                    background-color: #7c3aed;
                    color: white;
                    border: none;
                    border-radius: 4px;
                    padding: 4px 10px;
                    font-size: 11px;
                }
                QPushButton:hover {
                    background-color: #8b5cf6;
                }
            """)
            save_btn.clicked.connect(self.show_save_menu)
            header_layout.addWidget(save_btn)

        layout.addLayout(header_layout)

        # Content with rich text
        self.content_browser = QTextBrowser()
        self.content_browser.setOpenExternalLinks(True)
        self.content_browser.setFrameStyle(QFrame.NoFrame)

        # Convert markdown to HTML
        html_content = markdown_to_html(self.content)
        self.content_browser.setHtml(f"""
            <div style="color: #e5e7eb; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; font-size: 13px; line-height: 1.6;">
                {html_content}
            </div>
        """)

        self.content_browser.setStyleSheet("""
            QTextBrowser {
                background-color: transparent;
                color: #e5e7eb;
                border: none;
                padding: 0px;
                selection-background-color: #3b82f6;
            }
            QScrollBar:vertical {
                background-color: transparent;
                width: 8px;
            }
            QScrollBar::handle:vertical {
                background-color: #4b5563;
                border-radius: 4px;
                min-height: 20px;
            }
        """)

        # Calculate appropriate height
        doc = self.content_browser.document()
        doc.setTextWidth(400)
        doc_height = int(doc.size().height()) + 20
        self.content_browser.setMinimumHeight(min(doc_height, 500))
        self.content_browser.setMaximumHeight(600)

        layout.addWidget(self.content_browser)

    def copy_content(self):
        """Copy raw content to clipboard"""
        clipboard = QApplication.clipboard()
        clipboard.setText(self.content)
        # Brief visual feedback would be nice here

    def show_save_menu(self):
        """Show menu to save to highlight or screenshot"""
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #1f2937;
                color: #e5e7eb;
                border: 1px solid #374151;
                border-radius: 6px;
                padding: 4px;
            }
            QMenu::item {
                padding: 8px 16px;
                border-radius: 4px;
            }
            QMenu::item:selected {
                background-color: #3b82f6;
            }
        """)

        highlight_action = QAction("Save as highlight explanation", self)
        highlight_action.triggered.connect(lambda: self.save_to_highlight.emit(self.content))
        menu.addAction(highlight_action)

        screenshot_action = QAction("Save as screenshot description", self)
        screenshot_action.triggered.connect(lambda: self.save_to_screenshot.emit(self.content))
        menu.addAction(screenshot_action)

        menu.exec_(QCursor.pos())

    def resizeEvent(self, event):
        """Recalculate content height on resize"""
        super().resizeEvent(event)
        if hasattr(self, 'content_browser'):
            doc = self.content_browser.document()
            doc.setTextWidth(self.content_browser.viewport().width())
            doc_height = int(doc.size().height()) + 20
            self.content_browser.setMinimumHeight(min(doc_height, 500))


class ChatPanel(QWidget):
    """Enhanced chat panel with collapsible design and direct paper access"""

    explanation_saved = pyqtSignal(str, str)
    collapsed_changed = pyqtSignal(bool)
    paper_selected = pyqtSignal(int)  # Emitted when user selects a paper from dropdown

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_paper_id = None
        self.current_paper_data = None
        self.current_highlight_id = None
        self.current_screenshot_id = None
        self.current_pdf_path = None
        self.current_pdf_text = ""
        self.all_papers = []
        self.chat_history = []
        self.worker = None
        self.thread = None
        self.is_collapsed = False
        self.setup_ui()
        self.check_claude_cli()
        self.refresh_papers_list()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Collapsible header bar
        self.header_bar = QFrame()
        self.header_bar.setFixedHeight(44)
        self.header_bar.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #1e3a5f, stop:1 #0f172a);
                border-bottom: 1px solid #334155;
            }
        """)

        header_layout = QHBoxLayout(self.header_bar)
        header_layout.setContentsMargins(12, 0, 12, 0)

        # Collapse button
        self.collapse_btn = QToolButton()
        self.collapse_btn.setText("◀")
        self.collapse_btn.setFixedSize(28, 28)
        self.collapse_btn.setStyleSheet("""
            QToolButton {
                background-color: #334155;
                color: #94a3b8;
                border: none;
                border-radius: 6px;
                font-size: 12px;
                font-weight: bold;
            }
            QToolButton:hover {
                background-color: #475569;
                color: white;
            }
        """)
        self.collapse_btn.clicked.connect(self.toggle_collapse)
        header_layout.addWidget(self.collapse_btn)

        # Title
        title = QLabel("Chat with Claude")
        title.setStyleSheet("""
            color: #f1f5f9;
            font-size: 15px;
            font-weight: 600;
            background: transparent;
        """)
        header_layout.addWidget(title)

        header_layout.addStretch()

        # Status indicator
        self.cli_status = QLabel()
        self.cli_status.setStyleSheet("font-size: 11px; background: transparent;")
        header_layout.addWidget(self.cli_status)

        main_layout.addWidget(self.header_bar)

        # Content area (collapsible)
        self.content_widget = QWidget()
        content_layout = QVBoxLayout(self.content_widget)
        content_layout.setContentsMargins(12, 12, 12, 12)
        content_layout.setSpacing(10)

        self.content_widget.setStyleSheet("""
            QWidget {
                background-color: #0f172a;
            }
        """)

        # Paper selector section
        paper_section = QFrame()
        paper_section.setStyleSheet("""
            QFrame {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 8px;
            }
        """)
        paper_section_layout = QVBoxLayout(paper_section)
        paper_section_layout.setContentsMargins(12, 10, 12, 10)
        paper_section_layout.setSpacing(8)

        # Paper selector header
        paper_header = QHBoxLayout()
        paper_icon = QLabel("📚")
        paper_icon.setStyleSheet("font-size: 16px; background: transparent;")
        paper_header.addWidget(paper_icon)

        paper_title = QLabel("Paper Context")
        paper_title.setStyleSheet("""
            color: #f1f5f9;
            font-size: 13px;
            font-weight: 600;
            background: transparent;
        """)
        paper_header.addWidget(paper_title)
        paper_header.addStretch()

        refresh_btn = QPushButton("↻")
        refresh_btn.setFixedSize(24, 24)
        refresh_btn.setToolTip("Refresh papers list")
        refresh_btn.setStyleSheet("""
            QPushButton {
                background-color: #334155;
                color: #94a3b8;
                border: none;
                border-radius: 4px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #475569;
                color: white;
            }
        """)
        refresh_btn.clicked.connect(self.refresh_papers_list)
        paper_header.addWidget(refresh_btn)

        paper_section_layout.addLayout(paper_header)

        # Paper dropdown selector
        self.paper_selector = QComboBox()
        self.paper_selector.setStyleSheet("""
            QComboBox {
                background-color: #0f172a;
                color: #f1f5f9;
                border: 1px solid #475569;
                border-radius: 6px;
                padding: 8px 12px;
                font-size: 12px;
                min-height: 20px;
            }
            QComboBox::drop-down {
                border: none;
                width: 24px;
            }
            QComboBox::down-arrow {
                image: none;
                border: none;
            }
            QComboBox QAbstractItemView {
                background-color: #1e293b;
                color: #f1f5f9;
                selection-background-color: #3b82f6;
                border: 1px solid #334155;
                border-radius: 6px;
                padding: 4px;
            }
        """)
        self.paper_selector.currentIndexChanged.connect(self.on_paper_selector_changed)
        paper_section_layout.addWidget(self.paper_selector)

        # Current paper info
        self.context_frame = QFrame()
        self.context_frame.setStyleSheet("""
            QFrame {
                background-color: #0f172a;
                border: 1px solid #334155;
                border-radius: 6px;
            }
        """)
        context_layout = QHBoxLayout(self.context_frame)
        context_layout.setContentsMargins(10, 8, 10, 8)

        context_icon = QLabel("📄")
        context_icon.setStyleSheet("font-size: 14px; background: transparent;")
        context_layout.addWidget(context_icon)

        self.context_label = QLabel("No paper loaded")
        self.context_label.setStyleSheet("""
            color: #94a3b8;
            font-size: 11px;
            background: transparent;
        """)
        self.context_label.setWordWrap(True)
        context_layout.addWidget(self.context_label, 1)

        paper_section_layout.addWidget(self.context_frame)

        # PDF content indicator
        self.pdf_content_label = QLabel("PDF: Not loaded")
        self.pdf_content_label.setStyleSheet("""
            color: #6b7280;
            font-size: 10px;
            background: transparent;
        """)
        paper_section_layout.addWidget(self.pdf_content_label)

        content_layout.addWidget(paper_section)

        # Chat messages area
        self.chat_scroll = QScrollArea()
        self.chat_scroll.setWidgetResizable(True)
        self.chat_scroll.setStyleSheet("""
            QScrollArea {
                border: 1px solid #1e293b;
                border-radius: 10px;
                background-color: #0f172a;
            }
            QScrollBar:vertical {
                background-color: #0f172a;
                width: 10px;
                margin: 4px;
            }
            QScrollBar::handle:vertical {
                background-color: #334155;
                border-radius: 5px;
                min-height: 30px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: #475569;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)

        self.chat_content = QWidget()
        self.chat_content.setStyleSheet("background-color: #0f172a;")
        self.chat_layout = QVBoxLayout(self.chat_content)
        self.chat_layout.setContentsMargins(8, 8, 8, 8)
        self.chat_layout.setSpacing(8)
        self.chat_layout.addStretch()
        self.chat_scroll.setWidget(self.chat_content)

        content_layout.addWidget(self.chat_scroll, 1)

        # Quick actions
        actions_frame = QFrame()
        actions_frame.setStyleSheet("""
            QFrame {
                background-color: #1e293b;
                border-radius: 8px;
            }
        """)
        actions_layout = QHBoxLayout(actions_frame)
        actions_layout.setContentsMargins(8, 6, 8, 6)
        actions_layout.setSpacing(6)

        self.action_combo = QComboBox()
        self.action_combo.addItem("Quick prompts...", "")
        self.action_combo.addItem("📝 Summarize paper", "Provide a comprehensive summary of this research paper.")
        self.action_combo.addItem("🎯 Key findings", "What are the key findings and contributions?")
        self.action_combo.addItem("🔬 Methodology", "Explain the research methodology in detail.")
        self.action_combo.addItem("⚠️ Limitations", "What are the limitations and potential issues?")
        self.action_combo.addItem("💡 Explain selection", "Explain the currently highlighted text in detail.")
        self.action_combo.addItem("📊 Compare approaches", "How does this compare to other methods?")
        self.action_combo.setStyleSheet("""
            QComboBox {
                background-color: #334155;
                color: #f1f5f9;
                border: none;
                border-radius: 6px;
                padding: 8px 12px;
                font-size: 12px;
                min-width: 160px;
            }
            QComboBox::drop-down {
                border: none;
                width: 24px;
            }
            QComboBox::down-arrow {
                image: none;
                border: none;
            }
            QComboBox QAbstractItemView {
                background-color: #1e293b;
                color: #f1f5f9;
                selection-background-color: #3b82f6;
                border: 1px solid #334155;
                border-radius: 6px;
                padding: 4px;
            }
        """)
        self.action_combo.currentIndexChanged.connect(self.on_action_selected)
        actions_layout.addWidget(self.action_combo)

        actions_layout.addStretch()

        clear_btn = QPushButton("Clear")
        clear_btn.setStyleSheet("""
            QPushButton {
                background-color: #374151;
                color: #9ca3af;
                border: none;
                padding: 8px 16px;
                border-radius: 6px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #4b5563;
                color: #f3f4f6;
            }
        """)
        clear_btn.clicked.connect(self.clear_chat)
        actions_layout.addWidget(clear_btn)

        content_layout.addWidget(actions_frame)

        # Input area
        input_frame = QFrame()
        input_frame.setStyleSheet("""
            QFrame {
                background-color: #1e293b;
                border: 2px solid #334155;
                border-radius: 12px;
            }
        """)
        input_layout = QVBoxLayout(input_frame)
        input_layout.setContentsMargins(12, 10, 12, 10)
        input_layout.setSpacing(8)

        self.input_edit = QTextEdit()
        self.input_edit.setPlaceholderText("Ask anything about the paper...")
        self.input_edit.setMinimumHeight(60)
        self.input_edit.setMaximumHeight(120)
        self.input_edit.setStyleSheet("""
            QTextEdit {
                background-color: transparent;
                color: #f1f5f9;
                border: none;
                font-size: 14px;
                line-height: 1.5;
            }
            QTextEdit::placeholder {
                color: #6b7280;
            }
        """)
        input_layout.addWidget(self.input_edit)

        # Send button row
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        self.char_count = QLabel("0 chars")
        self.char_count.setStyleSheet("color: #6b7280; font-size: 11px; background: transparent;")
        btn_row.addWidget(self.char_count)

        btn_row.addStretch()

        self.send_btn = QPushButton("Send Message")
        self.send_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #10b981, stop:1 #059669);
                color: white;
                border: none;
                padding: 10px 24px;
                border-radius: 8px;
                font-weight: 600;
                font-size: 13px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #34d399, stop:1 #10b981);
            }
            QPushButton:disabled {
                background: #374151;
                color: #6b7280;
            }
        """)
        self.send_btn.clicked.connect(self.send_message)
        btn_row.addWidget(self.send_btn)

        input_layout.addLayout(btn_row)
        content_layout.addWidget(input_frame)

        # Loading indicator
        self.loading_frame = QFrame()
        self.loading_frame.setStyleSheet("""
            QFrame {
                background-color: #1e3a5f;
                border-radius: 8px;
            }
        """)
        loading_layout = QHBoxLayout(self.loading_frame)
        loading_layout.setContentsMargins(12, 8, 12, 8)

        self.loading_label = QLabel("⏳ Claude is thinking...")
        self.loading_label.setStyleSheet("color: #60a5fa; font-size: 13px; background: transparent;")
        loading_layout.addWidget(self.loading_label)

        loading_layout.addStretch()

        self.loading_frame.hide()
        content_layout.addWidget(self.loading_frame)

        main_layout.addWidget(self.content_widget)

        # Connect input change for char count
        self.input_edit.textChanged.connect(self.update_char_count)

    def update_char_count(self):
        """Update character count display"""
        count = len(self.input_edit.toPlainText())
        self.char_count.setText(f"{count} chars")

    def toggle_collapse(self):
        """Toggle collapsed state"""
        self.is_collapsed = not self.is_collapsed
        if self.is_collapsed:
            self.content_widget.hide()
            self.collapse_btn.setText("▶")
            self.setFixedWidth(50)
        else:
            self.content_widget.show()
            self.collapse_btn.setText("◀")
            self.setMinimumWidth(400)
            self.setMaximumWidth(16777215)  # Reset max width
        self.collapsed_changed.emit(self.is_collapsed)

    def check_claude_cli(self):
        """Check if Claude CLI is available"""
        try:
            result = subprocess.run(['claude', '--version'], capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                self.cli_status.setText("● Ready")
                self.cli_status.setStyleSheet("color: #10b981; font-size: 11px; background: transparent;")
                return True
        except:
            pass
        self.cli_status.setText("● Offline")
        self.cli_status.setStyleSheet("color: #ef4444; font-size: 11px; background: transparent;")
        return False

    def set_paper(self, paper_id: int):
        """Set the current paper context"""
        self.current_paper_id = paper_id
        if paper_id:
            self.current_paper_data = PaperManager.get_paper(paper_id)
            if self.current_paper_data:
                title = self.current_paper_data.get('title', 'Unknown')
                authors = self.current_paper_data.get('authors', 'Unknown')
                if len(title) > 40:
                    title = title[:37] + "..."
                self.context_label.setText(f"{title}\nby {authors}")
                self.context_label.setStyleSheet("color: #10b981; font-size: 11px; background: transparent;")
                self.context_frame.setStyleSheet("""
                    QFrame {
                        background-color: #14532d;
                        border: 1px solid #166534;
                        border-radius: 6px;
                    }
                """)

                # Load PDF text if path available
                pdf_path = self.current_paper_data.get('file_path')
                if pdf_path:
                    self.set_pdf_path(pdf_path)

                # Update selector to match
                self.paper_selector.blockSignals(True)
                for i in range(self.paper_selector.count()):
                    if self.paper_selector.itemData(i) == paper_id:
                        self.paper_selector.setCurrentIndex(i)
                        break
                self.paper_selector.blockSignals(False)
        else:
            self.current_paper_data = None
            self.current_pdf_text = ""
            self.current_pdf_path = None
            self.context_label.setText("No paper loaded")
            self.context_label.setStyleSheet("color: #94a3b8; font-size: 11px; background: transparent;")
            self.context_frame.setStyleSheet("""
                QFrame {
                    background-color: #0f172a;
                    border: 1px solid #334155;
                    border-radius: 6px;
                }
            """)
            self.pdf_content_label.setText("PDF: Not loaded")
            self.pdf_content_label.setStyleSheet("""
                color: #6b7280;
                font-size: 10px;
                background: transparent;
            """)

    def set_current_highlight(self, highlight_id: int):
        """Set current highlight for saving explanations"""
        self.current_highlight_id = highlight_id

    def set_current_screenshot(self, screenshot_id: int):
        """Set current screenshot for saving explanations"""
        self.current_screenshot_id = screenshot_id

    def build_system_prompt(self):
        """Build system prompt with paper context and full PDF content"""
        base_prompt = """You are an expert research assistant helping analyze academic papers.
Provide clear, accurate, and insightful responses. Use markdown formatting for clarity.
For mathematical expressions, use LaTeX notation with $ for inline and $$ for display math.
Reference specific sections or page numbers when relevant.
You have access to the full text of the current paper and can answer detailed questions about it."""

        # Add list of all available papers
        if self.all_papers:
            base_prompt += f"\n\n=== AVAILABLE PAPERS IN DATABASE ({len(self.all_papers)}) ===\n"
            for i, paper in enumerate(self.all_papers[:20], 1):  # Limit to 20 papers
                title = paper.get('title', 'Unknown')[:80]
                authors = paper.get('authors', 'Unknown')[:50]
                base_prompt += f"{i}. \"{title}\" - {authors}\n"
            if len(self.all_papers) > 20:
                base_prompt += f"... and {len(self.all_papers) - 20} more papers\n"

        if self.current_paper_data:
            paper_context = f"\n\n=== CURRENT PAPER (SELECTED) ===\n"
            paper_context += f"Title: {self.current_paper_data.get('title', 'Unknown')}\n"
            paper_context += f"Authors: {self.current_paper_data.get('authors', 'Unknown')}\n"

            if self.current_paper_data.get('journal'):
                paper_context += f"Journal: {self.current_paper_data.get('journal')}\n"
            if self.current_paper_data.get('publication_year'):
                paper_context += f"Year: {self.current_paper_data.get('publication_year')}\n"

            if self.current_paper_data.get('suggestions'):
                paper_context += f"\nResearcher Notes: {self.current_paper_data.get('suggestions')}\n"

            # Add highlights
            if self.current_paper_id:
                highlights = HighlightManager.get_highlights_by_paper(self.current_paper_id)
                if highlights:
                    paper_context += f"\n=== HIGHLIGHTED SECTIONS ({len(highlights)}) ===\n"
                    for h in highlights[:15]:
                        cat = h.get('category', 'important')
                        page = h.get('page_number', 0) + 1
                        text = h.get('highlighted_text', '')[:500]
                        explanation = h.get('explanation', '')
                        paper_context += f"\n[{cat.upper()}] (Page {page}):\n\"{text}\"\n"
                        if explanation:
                            paper_context += f"Explanation: {explanation[:200]}\n"

            # Add full PDF text content
            if self.current_pdf_text:
                paper_context += f"\n\n=== FULL PAPER TEXT CONTENT ===\n"
                paper_context += self.current_pdf_text

            return base_prompt + paper_context

        return base_prompt

    def on_action_selected(self, index):
        """Handle quick action selection"""
        if index > 0:
            prompt = self.action_combo.currentData()
            if prompt:
                self.input_edit.setText(prompt)
            self.action_combo.setCurrentIndex(0)

    def send_message(self):
        """Send message to Claude via CLI"""
        if not self.check_claude_cli():
            QMessageBox.warning(self, "Error", "Claude CLI not available.")
            return

        message = self.input_edit.toPlainText().strip()
        if not message:
            return

        self.add_message('user', message)
        self.chat_history.append({'role': 'user', 'content': message})
        self.input_edit.clear()

        self.send_btn.setEnabled(False)
        self.loading_frame.show()

        # Build conversation context
        conversation = ""
        for msg in self.chat_history[:-1][-6:]:  # Last 6 messages for context
            role = "User" if msg['role'] == 'user' else "Assistant"
            conversation += f"{role}: {msg['content'][:500]}\n"

        full_prompt = message
        if conversation:
            full_prompt = f"Recent conversation:\n{conversation}\n\nCurrent question: {message}"

        self.thread = QThread()
        self.worker = ChatWorker(full_prompt, self.build_system_prompt())
        self.worker.moveToThread(self.thread)

        self.thread.started.connect(self.worker.run)
        self.worker.response_ready.connect(self.on_response)
        self.worker.error_occurred.connect(self.on_error)
        self.worker.finished.connect(self.on_finished)

        self.thread.start()

    def add_message(self, role: str, content: str):
        """Add a message to the chat display"""
        msg = ChatMessage(role, content)
        msg.save_to_highlight.connect(self.on_save_to_highlight)
        msg.save_to_screenshot.connect(self.on_save_to_screenshot)
        self.chat_layout.insertWidget(self.chat_layout.count() - 1, msg)

        QApplication.processEvents()
        self.chat_scroll.verticalScrollBar().setValue(
            self.chat_scroll.verticalScrollBar().maximum()
        )

    def on_save_to_highlight(self, content: str):
        """Save chat response to current highlight"""
        if self.current_highlight_id:
            HighlightManager.update_explanation(self.current_highlight_id, content)
            QMessageBox.information(self, "Saved", "Explanation saved to highlight!")
            self.explanation_saved.emit('highlight', content)
        else:
            QMessageBox.warning(self, "No Selection",
                "Click on a highlight card first to select it.")

    def on_save_to_screenshot(self, content: str):
        """Save chat response to current screenshot"""
        if self.current_screenshot_id:
            ScreenshotManager.update_description(self.current_screenshot_id, content)
            QMessageBox.information(self, "Saved", "Description saved to screenshot!")
            self.explanation_saved.emit('screenshot', content)
        else:
            QMessageBox.warning(self, "No Selection",
                "Select a screenshot first from the gallery.")

    def on_response(self, response: str):
        """Handle Claude's response"""
        self.add_message('assistant', response)
        self.chat_history.append({'role': 'assistant', 'content': response})

    def on_error(self, error: str):
        """Handle CLI error"""
        QMessageBox.critical(self, "Error", f"Failed to get response:\n{error}")

    def on_finished(self):
        """Cleanup after CLI call"""
        self.send_btn.setEnabled(True)
        self.loading_frame.hide()

        if self.thread:
            self.thread.quit()
            self.thread.wait()
            self.thread = None
            self.worker = None

    def clear_chat(self):
        """Clear chat history"""
        self.chat_history = []
        while self.chat_layout.count() > 1:
            item = self.chat_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def refresh_papers_list(self):
        """Refresh the list of available papers from database"""
        self.paper_selector.blockSignals(True)
        self.paper_selector.clear()
        self.paper_selector.addItem("Select a paper...", None)

        self.all_papers = PaperManager.get_all_papers()

        for paper in self.all_papers:
            title = paper.get('title', 'Unknown')
            if len(title) > 60:
                title = title[:57] + "..."
            paper_id = paper.get('id')
            self.paper_selector.addItem(f"📄 {title}", paper_id)

        # Re-select current paper if set
        if self.current_paper_id:
            for i in range(self.paper_selector.count()):
                if self.paper_selector.itemData(i) == self.current_paper_id:
                    self.paper_selector.setCurrentIndex(i)
                    break

        self.paper_selector.blockSignals(False)

    def on_paper_selector_changed(self, index):
        """Handle paper selection from dropdown"""
        paper_id = self.paper_selector.itemData(index)
        if paper_id and paper_id != self.current_paper_id:
            self.set_paper(paper_id)
            self.paper_selected.emit(paper_id)

    def extract_pdf_text(self, pdf_path: str, max_pages: int = 30) -> str:
        """Extract text content from PDF file"""
        if not HAS_FITZ:
            return "[PDF text extraction not available - install PyMuPDF]"

        if not pdf_path or not os.path.exists(pdf_path):
            return ""

        try:
            doc = fitz.open(pdf_path)
            text_parts = []
            total_pages = min(len(doc), max_pages)

            for page_num in range(total_pages):
                page = doc[page_num]
                page_text = page.get_text("text")
                if page_text.strip():
                    text_parts.append(f"\n--- PAGE {page_num + 1} ---\n{page_text}")

            doc.close()

            full_text = "\n".join(text_parts)
            # Limit to ~50k characters to avoid overwhelming context
            if len(full_text) > 50000:
                full_text = full_text[:50000] + "\n\n[... truncated for length ...]"

            return full_text

        except Exception as e:
            return f"[Error extracting PDF text: {str(e)}]"

    def set_pdf_path(self, pdf_path: str):
        """Set the current PDF path and extract its text"""
        self.current_pdf_path = pdf_path
        if pdf_path and os.path.exists(pdf_path):
            self.current_pdf_text = self.extract_pdf_text(pdf_path)
            char_count = len(self.current_pdf_text)
            self.pdf_content_label.setText(f"PDF: {char_count:,} chars loaded")
            self.pdf_content_label.setStyleSheet("""
                color: #10b981;
                font-size: 10px;
                background: transparent;
            """)
        else:
            self.current_pdf_text = ""
            self.pdf_content_label.setText("PDF: Not loaded")
            self.pdf_content_label.setStyleSheet("""
                color: #6b7280;
                font-size: 10px;
                background: transparent;
            """)
