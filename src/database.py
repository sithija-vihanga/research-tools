"""
Database module for Research Paper Reader
Handles storage of highlights, facts, and images
"""

import sqlite3
import os
from datetime import datetime
from typing import List, Dict, Optional, Tuple
import json

DATABASE_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'research_highlights.db')

# Highlight categories with their colors
HIGHLIGHT_CATEGORIES = {
    'highly_relevant': {'color': '#2ECC71', 'name': 'Highly Relevant', 'hex': '#2ECC71'},
    'contradicting': {'color': '#E74C3C', 'name': 'Contradicting', 'hex': '#E74C3C'},
    'important': {'color': '#F1C40F', 'name': 'Important', 'hex': '#F1C40F'},
    'question': {'color': '#E91E63', 'name': 'Question/Review', 'hex': '#E91E63'},
    'reference': {'color': '#3498DB', 'name': 'Reference', 'hex': '#3498DB'},
    'methodology': {'color': '#9B59B6', 'name': 'Methodology', 'hex': '#9B59B6'},
}


def get_connection():
    """Get database connection"""
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_database():
    """Initialize the database with required tables"""
    conn = get_connection()
    cursor = conn.cursor()

    # Papers table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS papers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            authors TEXT,
            file_path TEXT NOT NULL UNIQUE,
            added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            notes TEXT,
            suggestions TEXT,
            references_text TEXT,
            citation_count INTEGER DEFAULT 0,
            citation_date TEXT,
            doi TEXT,
            publication_year INTEGER,
            journal TEXT,
            highlighted_pdf_path TEXT
        )
    ''')

    # Migration: Add new columns to existing papers table if they don't exist
    try:
        cursor.execute('ALTER TABLE papers ADD COLUMN suggestions TEXT')
    except sqlite3.OperationalError:
        pass  # Column already exists
    try:
        cursor.execute('ALTER TABLE papers ADD COLUMN references_text TEXT')
    except sqlite3.OperationalError:
        pass
    try:
        cursor.execute('ALTER TABLE papers ADD COLUMN citation_count INTEGER DEFAULT 0')
    except sqlite3.OperationalError:
        pass
    try:
        cursor.execute('ALTER TABLE papers ADD COLUMN citation_date TEXT')
    except sqlite3.OperationalError:
        pass
    try:
        cursor.execute('ALTER TABLE papers ADD COLUMN doi TEXT')
    except sqlite3.OperationalError:
        pass
    try:
        cursor.execute('ALTER TABLE papers ADD COLUMN publication_year INTEGER')
    except sqlite3.OperationalError:
        pass
    try:
        cursor.execute('ALTER TABLE papers ADD COLUMN journal TEXT')
    except sqlite3.OperationalError:
        pass
    try:
        cursor.execute('ALTER TABLE papers ADD COLUMN highlighted_pdf_path TEXT')
    except sqlite3.OperationalError:
        pass

    # Highlights table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS highlights (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            paper_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            highlighted_text TEXT NOT NULL,
            explanation TEXT,
            page_number INTEGER NOT NULL,
            chapter TEXT,
            section TEXT,
            line_start INTEGER,
            line_end INTEGER,
            rect_x0 REAL,
            rect_y0 REAL,
            rect_x1 REAL,
            rect_y1 REAL,
            created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (paper_id) REFERENCES papers(id) ON DELETE CASCADE
        )
    ''')

    # Facts table - extracted facts from highlights
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS facts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            highlight_id INTEGER NOT NULL,
            fact_text TEXT NOT NULL,
            category TEXT NOT NULL,
            paper_title TEXT,
            page_number INTEGER,
            chapter TEXT,
            section TEXT,
            line_reference TEXT,
            created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            tags TEXT,
            FOREIGN KEY (highlight_id) REFERENCES highlights(id) ON DELETE CASCADE
        )
    ''')

    # Screenshots/Images table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS screenshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            paper_id INTEGER NOT NULL,
            highlight_id INTEGER,
            image_path TEXT NOT NULL,
            description TEXT,
            page_number INTEGER,
            category TEXT,
            created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (paper_id) REFERENCES papers(id) ON DELETE CASCADE,
            FOREIGN KEY (highlight_id) REFERENCES highlights(id) ON DELETE SET NULL
        )
    ''')

    # Presentation items table - for creating presentations
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS presentation_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            presentation_name TEXT NOT NULL,
            item_type TEXT NOT NULL,
            item_id INTEGER NOT NULL,
            slide_order INTEGER DEFAULT 0,
            custom_title TEXT,
            custom_notes TEXT,
            created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Presentations table - for grouping presentation items
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS presentations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            author TEXT DEFAULT 'Sithija Vihanga Ranaraja',
            created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            output_path TEXT
        )
    ''')

    # Migration: Add selected_for_presentation column to highlights and screenshots
    try:
        cursor.execute('ALTER TABLE highlights ADD COLUMN selected_for_presentation INTEGER DEFAULT 0')
    except sqlite3.OperationalError:
        pass
    try:
        cursor.execute('ALTER TABLE screenshots ADD COLUMN selected_for_presentation INTEGER DEFAULT 0')
    except sqlite3.OperationalError:
        pass

    conn.commit()
    conn.close()


class PaperManager:
    """Manage paper records"""

    @staticmethod
    def add_paper(title: str, file_path: str, authors: str = None, notes: str = None) -> int:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO papers (title, authors, file_path, notes)
            VALUES (?, ?, ?, ?)
        ''', (title, authors, file_path, notes))
        paper_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return paper_id

    @staticmethod
    def get_paper(paper_id: int) -> Optional[Dict]:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM papers WHERE id = ?', (paper_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def get_paper_by_path(file_path: str) -> Optional[Dict]:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM papers WHERE file_path = ?', (file_path,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def get_all_papers() -> List[Dict]:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM papers ORDER BY added_date DESC')
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    @staticmethod
    def delete_paper(paper_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM papers WHERE id = ?', (paper_id,))
        conn.commit()
        conn.close()

    @staticmethod
    def update_paper_metadata(paper_id: int, suggestions: str = None, references_text: str = None,
                               citation_count: int = None, citation_date: str = None,
                               doi: str = None, publication_year: int = None,
                               journal: str = None, notes: str = None):
        """Update paper metadata fields"""
        conn = get_connection()
        cursor = conn.cursor()

        updates = []
        values = []

        if suggestions is not None:
            updates.append('suggestions = ?')
            values.append(suggestions)
        if references_text is not None:
            updates.append('references_text = ?')
            values.append(references_text)
        if citation_count is not None:
            updates.append('citation_count = ?')
            values.append(citation_count)
        if citation_date is not None:
            updates.append('citation_date = ?')
            values.append(citation_date)
        if doi is not None:
            updates.append('doi = ?')
            values.append(doi)
        if publication_year is not None:
            updates.append('publication_year = ?')
            values.append(publication_year)
        if journal is not None:
            updates.append('journal = ?')
            values.append(journal)
        if notes is not None:
            updates.append('notes = ?')
            values.append(notes)

        if updates:
            values.append(paper_id)
            cursor.execute(f'''
                UPDATE papers SET {', '.join(updates)} WHERE id = ?
            ''', values)
            conn.commit()
        conn.close()

    @staticmethod
    def update_highlighted_pdf_path(paper_id: int, path: str):
        """Update the highlighted PDF path"""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE papers SET highlighted_pdf_path = ? WHERE id = ?', (path, paper_id))
        conn.commit()
        conn.close()


class HighlightManager:
    """Manage highlight records"""

    @staticmethod
    def add_highlight(paper_id: int, category: str, highlighted_text: str,
                      page_number: int, rect: Tuple[float, float, float, float] = None,
                      explanation: str = None, chapter: str = None,
                      section: str = None, line_start: int = None, line_end: int = None) -> int:
        conn = get_connection()
        cursor = conn.cursor()

        rect_x0, rect_y0, rect_x1, rect_y1 = rect if rect else (None, None, None, None)

        cursor.execute('''
            INSERT INTO highlights (paper_id, category, highlighted_text, explanation,
                page_number, chapter, section, line_start, line_end,
                rect_x0, rect_y0, rect_x1, rect_y1)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (paper_id, category, highlighted_text, explanation, page_number,
              chapter, section, line_start, line_end, rect_x0, rect_y0, rect_x1, rect_y1))
        highlight_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return highlight_id

    @staticmethod
    def update_explanation(highlight_id: int, explanation: str):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE highlights SET explanation = ? WHERE id = ?',
                       (explanation, highlight_id))
        conn.commit()
        conn.close()

    @staticmethod
    def get_highlights_by_paper(paper_id: int) -> List[Dict]:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM highlights WHERE paper_id = ? ORDER BY page_number, created_date
        ''', (paper_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    @staticmethod
    def get_highlights_by_category(category: str) -> List[Dict]:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT h.*, p.title as paper_title, p.authors as paper_authors
            FROM highlights h
            JOIN papers p ON h.paper_id = p.id
            WHERE h.category = ?
            ORDER BY h.created_date DESC
        ''', (category,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    @staticmethod
    def get_all_highlights() -> List[Dict]:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT h.*, p.title as paper_title, p.authors as paper_authors
            FROM highlights h
            JOIN papers p ON h.paper_id = p.id
            ORDER BY h.created_date DESC
        ''')
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    @staticmethod
    def delete_highlight(highlight_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM highlights WHERE id = ?', (highlight_id,))
        conn.commit()
        conn.close()

    @staticmethod
    def toggle_presentation_selection(highlight_id: int, selected: bool):
        """Toggle selection for presentation"""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE highlights SET selected_for_presentation = ? WHERE id = ?',
                       (1 if selected else 0, highlight_id))
        conn.commit()
        conn.close()

    @staticmethod
    def get_selected_for_presentation() -> List[Dict]:
        """Get highlights selected for presentation"""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT h.*, p.title as paper_title, p.authors as paper_authors
            FROM highlights h
            JOIN papers p ON h.paper_id = p.id
            WHERE h.selected_for_presentation = 1
            ORDER BY h.paper_id, h.page_number
        ''')
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]


class FactManager:
    """Manage fact records"""

    @staticmethod
    def add_fact(highlight_id: int, fact_text: str, category: str,
                 paper_title: str, page_number: int, chapter: str = None,
                 section: str = None, line_reference: str = None, tags: str = None) -> int:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO facts (highlight_id, fact_text, category, paper_title,
                page_number, chapter, section, line_reference, tags)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (highlight_id, fact_text, category, paper_title, page_number,
              chapter, section, line_reference, tags))
        fact_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return fact_id

    @staticmethod
    def get_facts_by_category(category: str) -> List[Dict]:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM facts WHERE category = ? ORDER BY created_date DESC
        ''', (category,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    @staticmethod
    def get_all_facts() -> List[Dict]:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM facts ORDER BY created_date DESC')
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    @staticmethod
    def search_facts(query: str) -> List[Dict]:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM facts
            WHERE fact_text LIKE ? OR tags LIKE ? OR paper_title LIKE ?
            ORDER BY created_date DESC
        ''', (f'%{query}%', f'%{query}%', f'%{query}%'))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    @staticmethod
    def delete_fact(fact_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM facts WHERE id = ?', (fact_id,))
        conn.commit()
        conn.close()


class ScreenshotManager:
    """Manage screenshot records"""

    @staticmethod
    def add_screenshot(paper_id: int, image_path: str, page_number: int,
                       highlight_id: int = None, description: str = None,
                       category: str = None) -> int:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO screenshots (paper_id, highlight_id, image_path, description,
                page_number, category)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (paper_id, highlight_id, image_path, description, page_number, category))
        screenshot_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return screenshot_id

    @staticmethod
    def get_screenshots_by_paper(paper_id: int) -> List[Dict]:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM screenshots WHERE paper_id = ? ORDER BY page_number
        ''', (paper_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    @staticmethod
    def get_all_screenshots() -> List[Dict]:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT s.*, p.title as paper_title
            FROM screenshots s
            JOIN papers p ON s.paper_id = p.id
            ORDER BY s.created_date DESC
        ''')
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    @staticmethod
    def delete_screenshot(screenshot_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM screenshots WHERE id = ?', (screenshot_id,))
        conn.commit()
        conn.close()

    @staticmethod
    def update_description(screenshot_id: int, description: str):
        """Update screenshot description"""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE screenshots SET description = ? WHERE id = ?
        ''', (description, screenshot_id))
        conn.commit()
        conn.close()


class PresentationManager:
    """Manage presentation records"""

    @staticmethod
    def create_presentation(name: str, description: str = None, author: str = 'Sithija Vihanga Ranaraja') -> int:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO presentations (name, description, author)
            VALUES (?, ?, ?)
        ''', (name, description, author))
        presentation_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return presentation_id

    @staticmethod
    def add_item_to_presentation(presentation_id: int, item_type: str, item_id: int,
                                  slide_order: int = 0, custom_title: str = None,
                                  custom_notes: str = None) -> int:
        conn = get_connection()
        cursor = conn.cursor()
        # Get presentation name
        cursor.execute('SELECT name FROM presentations WHERE id = ?', (presentation_id,))
        row = cursor.fetchone()
        presentation_name = row['name'] if row else f'Presentation {presentation_id}'

        cursor.execute('''
            INSERT INTO presentation_items (presentation_name, item_type, item_id, slide_order, custom_title, custom_notes)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (presentation_name, item_type, item_id, slide_order, custom_title, custom_notes))
        item_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return item_id

    @staticmethod
    def get_presentation(presentation_id: int) -> Optional[Dict]:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM presentations WHERE id = ?', (presentation_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def get_all_presentations() -> List[Dict]:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM presentations ORDER BY created_date DESC')
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    @staticmethod
    def get_presentation_items(presentation_id: int) -> List[Dict]:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT name FROM presentations WHERE id = ?', (presentation_id,))
        row = cursor.fetchone()
        if not row:
            conn.close()
            return []
        presentation_name = row['name']

        cursor.execute('''
            SELECT * FROM presentation_items
            WHERE presentation_name = ?
            ORDER BY slide_order
        ''', (presentation_name,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    @staticmethod
    def update_presentation_output(presentation_id: int, output_path: str):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE presentations SET output_path = ? WHERE id = ?',
                       (output_path, presentation_id))
        conn.commit()
        conn.close()

    @staticmethod
    def delete_presentation(presentation_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        # Get name to delete items
        cursor.execute('SELECT name FROM presentations WHERE id = ?', (presentation_id,))
        row = cursor.fetchone()
        if row:
            cursor.execute('DELETE FROM presentation_items WHERE presentation_name = ?', (row['name'],))
        cursor.execute('DELETE FROM presentations WHERE id = ?', (presentation_id,))
        conn.commit()
        conn.close()

    @staticmethod
    def delete_presentation_item(item_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM presentation_items WHERE id = ?', (item_id,))
        conn.commit()
        conn.close()


# Initialize database on import
init_database()
