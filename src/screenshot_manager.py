"""
Screenshot Manager for capturing and storing images from PDFs
"""

import os
from datetime import datetime
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QDialog, QLineEdit, QTextEdit, QComboBox, QFileDialog,
    QMessageBox, QScrollArea, QGridLayout, QFrame
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QPixmap

from database import HIGHLIGHT_CATEGORIES, ScreenshotManager as DBScreenshotManager

SCREENSHOTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'screenshots')


class ScreenshotDialog(QDialog):
    """Dialog for saving screenshots with metadata"""

    def __init__(self, pixmap: QPixmap, paper_id: int, page_number: int, parent=None):
        super().__init__(parent)
        self.pixmap = pixmap
        self.paper_id = paper_id
        self.page_number = page_number
        self.saved_path = None

        self.setWindowTitle("Save Screenshot")
        self.setMinimumSize(500, 600)
        self.setup_ui()

    def setup_ui(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #1e1e1e;
            }
            QLabel {
                color: #e0e0e0;
            }
            QLineEdit, QTextEdit {
                background-color: #2d2d2d;
                color: #e0e0e0;
                border: 1px solid #3d3d3d;
                border-radius: 4px;
                padding: 8px;
            }
            QComboBox {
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
            QPushButton#cancelBtn {
                background-color: #7f8c8d;
            }
            QPushButton#cancelBtn:hover {
                background-color: #95a5a6;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(15)

        # Preview
        preview_label = QLabel("Screenshot Preview:")
        preview_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(preview_label)

        preview = QLabel()
        preview.setAlignment(Qt.AlignCenter)
        preview.setStyleSheet("""
            background-color: #252525;
            border: 1px solid #3d3d3d;
            border-radius: 4px;
            padding: 10px;
        """)
        scaled_pixmap = self.pixmap.scaled(450, 300, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        preview.setPixmap(scaled_pixmap)
        layout.addWidget(preview)

        # Description
        desc_label = QLabel("Description:")
        layout.addWidget(desc_label)

        self.description_edit = QTextEdit()
        self.description_edit.setPlaceholderText("Enter a description for this screenshot...")
        self.description_edit.setMaximumHeight(80)
        layout.addWidget(self.description_edit)

        # Category
        cat_layout = QHBoxLayout()
        cat_label = QLabel("Category:")
        cat_layout.addWidget(cat_label)

        self.category_combo = QComboBox()
        self.category_combo.addItem("None", None)
        for key, value in HIGHLIGHT_CATEGORIES.items():
            self.category_combo.addItem(value['name'], key)
        cat_layout.addWidget(self.category_combo)
        cat_layout.addStretch()

        layout.addLayout(cat_layout)

        # Page info
        page_info = QLabel(f"Page: {self.page_number + 1}")
        page_info.setStyleSheet("color: #888888;")
        layout.addWidget(page_info)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setObjectName("cancelBtn")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        save_btn = QPushButton("Save Screenshot")
        save_btn.clicked.connect(self.save_screenshot)
        btn_layout.addWidget(save_btn)

        layout.addLayout(btn_layout)

    def save_screenshot(self):
        """Save the screenshot to disk and database"""
        os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

        # Generate filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"screenshot_{self.paper_id}_{self.page_number}_{timestamp}.png"
        filepath = os.path.join(SCREENSHOTS_DIR, filename)

        # Save image
        self.pixmap.save(filepath, "PNG")

        # Save to database
        description = self.description_edit.toPlainText()
        category = self.category_combo.currentData()

        DBScreenshotManager.add_screenshot(
            paper_id=self.paper_id,
            image_path=filepath,
            page_number=self.page_number,
            description=description,
            category=category
        )

        self.saved_path = filepath
        self.accept()


class ScreenshotGallery(QWidget):
    """Gallery widget for viewing screenshots"""

    screenshot_clicked = pyqtSignal(str)  # image_path

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        self.setStyleSheet("""
            QWidget {
                background-color: #1e1e1e;
            }
        """)

        # Title
        title = QLabel("Screenshots")
        title.setStyleSheet("""
            color: #ffffff;
            font-size: 16px;
            font-weight: bold;
            padding: 10px;
        """)
        layout.addWidget(title)

        # Scroll area for gallery
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: #1e1e1e;
            }
        """)

        self.gallery_widget = QWidget()
        self.gallery_layout = QGridLayout(self.gallery_widget)
        self.gallery_layout.setSpacing(10)

        scroll.setWidget(self.gallery_widget)
        layout.addWidget(scroll)

    def load_screenshots(self, paper_id: int = None):
        """Load screenshots from database"""
        # Clear existing
        while self.gallery_layout.count():
            item = self.gallery_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if paper_id:
            screenshots = DBScreenshotManager.get_screenshots_by_paper(paper_id)
        else:
            screenshots = DBScreenshotManager.get_all_screenshots()

        for i, s in enumerate(screenshots):
            row = i // 2
            col = i % 2

            card = self.create_card(s)
            self.gallery_layout.addWidget(card, row, col)

    def create_card(self, screenshot: dict):
        """Create a screenshot card"""
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background-color: #252525;
                border-radius: 4px;
                padding: 5px;
            }
            QFrame:hover {
                background-color: #2d2d2d;
            }
        """)
        card.setCursor(Qt.PointingHandCursor)

        layout = QVBoxLayout(card)

        # Image
        img_label = QLabel()
        img_label.setFixedSize(180, 120)
        img_label.setAlignment(Qt.AlignCenter)

        try:
            pixmap = QPixmap(screenshot['image_path'])
            if not pixmap.isNull():
                scaled = pixmap.scaled(180, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                img_label.setPixmap(scaled)
            else:
                img_label.setText("Not found")
                img_label.setStyleSheet("color: #888888;")
        except:
            img_label.setText("Error")
            img_label.setStyleSheet("color: #E74C3C;")

        layout.addWidget(img_label)

        # Info
        page_label = QLabel(f"Page {screenshot.get('page_number', 0) + 1}")
        page_label.setStyleSheet("color: #888888; font-size: 11px;")
        layout.addWidget(page_label)

        if screenshot.get('description'):
            desc = screenshot['description'][:30] + '...' if len(screenshot['description']) > 30 else screenshot['description']
            desc_label = QLabel(desc)
            desc_label.setStyleSheet("color: #e0e0e0; font-size: 11px;")
            layout.addWidget(desc_label)

        # Make clickable
        card.mousePressEvent = lambda e, path=screenshot['image_path']: self.screenshot_clicked.emit(path)

        return card


class ScreenshotViewer(QDialog):
    """Full-size screenshot viewer"""

    def __init__(self, image_path: str, parent=None):
        super().__init__(parent)
        self.image_path = image_path

        self.setWindowTitle("Screenshot Viewer")
        self.setMinimumSize(800, 600)
        self.setup_ui()

    def setup_ui(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #1e1e1e;
            }
            QPushButton {
                background-color: #3498DB;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #2980B9;
            }
        """)

        layout = QVBoxLayout(self)

        # Image
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; }")

        img_label = QLabel()
        img_label.setAlignment(Qt.AlignCenter)

        try:
            pixmap = QPixmap(self.image_path)
            img_label.setPixmap(pixmap)
        except:
            img_label.setText("Error loading image")
            img_label.setStyleSheet("color: #E74C3C; font-size: 18px;")

        scroll.setWidget(img_label)
        layout.addWidget(scroll)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        save_btn = QPushButton("Save As...")
        save_btn.clicked.connect(self.save_as)
        btn_layout.addWidget(save_btn)

        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        btn_layout.addWidget(close_btn)

        layout.addLayout(btn_layout)

    def save_as(self):
        """Save screenshot to a new location"""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Screenshot", "", "PNG Files (*.png);;JPEG Files (*.jpg)"
        )

        if file_path:
            pixmap = QPixmap(self.image_path)
            pixmap.save(file_path)
            QMessageBox.information(self, "Saved", f"Screenshot saved to {file_path}")
