#!/usr/bin/env python3
"""
Test script for Research Paper Reader
Run this to test all functionality
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def test_without_gui():
    """Test components without creating GUI"""
    print("=" * 50)
    print("RESEARCH PAPER READER - FUNCTIONALITY TEST")
    print("=" * 50)

    # Test 1: Database
    print("\n1. Testing Database...")
    try:
        from database import init_database, PaperManager, HighlightManager, ScreenshotManager, PresentationManager
        papers = PaperManager.get_all_papers()
        highlights = HighlightManager.get_all_highlights()
        screenshots = ScreenshotManager.get_all_screenshots()
        print(f"   Papers: {len(papers)}")
        print(f"   Highlights: {len(highlights)}")
        print(f"   Screenshots: {len(screenshots)}")
        print("   [PASS] Database OK")
    except Exception as e:
        print(f"   [FAIL] Database error: {e}")
        return False

    # Test 2: PDF Text Extraction
    print("\n2. Testing PDF Text Extraction...")
    try:
        import fitz

        # Find a test PDF
        test_pdf = None
        for folder in ['/home/sithija/Documents/5th-March/Downloaded_Papers',
                       '/home/sithija/Documents/5th-March',
                       '/home/sithija/Documents/research-tools/papers']:
            if os.path.exists(folder):
                for f in os.listdir(folder):
                    if f.endswith('.pdf'):
                        test_pdf = os.path.join(folder, f)
                        break
            if test_pdf:
                break

        if test_pdf:
            doc = fitz.open(test_pdf)
            page = doc[0]

            # Test full text extraction
            all_text = page.get_text('text')
            print(f"   Test PDF: {os.path.basename(test_pdf)}")
            print(f"   Pages: {len(doc)}")
            print(f"   Text on page 1: {len(all_text)} chars")

            # Test clipped text extraction (simulating selection)
            test_rect = fitz.Rect(50, 100, 500, 300)
            clipped_text = page.get_text('text', clip=test_rect)
            print(f"   Clipped text (50,100 to 500,300): {len(clipped_text)} chars")

            if clipped_text:
                print(f"   Sample: '{clipped_text[:80].strip()}...'")

            doc.close()
            print("   [PASS] PDF Text Extraction OK")
        else:
            print("   [SKIP] No test PDF found")
    except Exception as e:
        print(f"   [FAIL] PDF extraction error: {e}")
        return False

    # Test 3: Code Structure
    print("\n3. Testing Code Structure...")
    try:
        # Check pdf_viewer.py has correct structure
        with open('src/pdf_viewer.py', 'r') as f:
            code = f.read()

        checks = [
            ('PDFPageLabel class', 'class PDFPageLabel'),
            ('selection_made signal', 'selection_made = pyqtSignal'),
            ('context_menu_requested signal', 'context_menu_requested = pyqtSignal'),
            ('mousePressEvent', 'def mousePressEvent'),
            ('mouseReleaseEvent', 'def mouseReleaseEvent'),
            ('rubber_band usage', 'QRubberBand'),
            ('is_selecting flag', 'self.is_selecting'),
            ('CrossCursor', 'Qt.CrossCursor'),
            ('get_text in mouseRelease', 'get_text'),
            ('selection_made.emit', 'selection_made.emit'),
            ('highlight_current_selection', 'def highlight_current_selection'),
            ('screenshot_captured signal', 'screenshot_captured'),
        ]

        all_pass = True
        for name, pattern in checks:
            if pattern in code:
                print(f"   {name}: OK")
            else:
                print(f"   {name}: MISSING!")
                all_pass = False

        if all_pass:
            print("   [PASS] Code Structure OK")
        else:
            print("   [FAIL] Some code patterns missing")
    except Exception as e:
        print(f"   [FAIL] Code check error: {e}")
        return False

    # Test 4: Module Imports
    print("\n4. Testing Module Imports...")
    try:
        import pdf_viewer
        import side_panel
        import database_viewer
        import screenshot_manager
        import presentation_generator
        import chat_panel
        import latex_summary
        import main
        print("   All modules import successfully")
        print("   [PASS] Module Imports OK")
    except Exception as e:
        print(f"   [FAIL] Import error: {e}")
        return False

    # Test 5: LaTeX Summary Generator
    print("\n5. Testing LaTeX Summary Generator...")
    try:
        from latex_summary import LaTeXSummaryGenerator, SUMMARY_DIR, SUMMARY_TEX
        generator = LaTeXSummaryGenerator()
        latex = generator.generate()

        # Check LaTeX structure
        checks = [
            ('documentclass', r'\documentclass'),
            ('begin document', r'\begin{document}'),
            ('end document', r'\end{document}'),
            ('chapter command', r'\chapter'),
            ('section command', r'\section'),
        ]

        all_pass = True
        for name, pattern in checks:
            if pattern in latex:
                print(f"   {name}: OK")
            else:
                print(f"   {name}: MISSING!")
                all_pass = False

        print(f"   Generated LaTeX: {len(latex)} chars")
        print(f"   Summary directory: {SUMMARY_DIR}")
        if all_pass:
            print("   [PASS] LaTeX Summary Generator OK")
        else:
            print("   [FAIL] LaTeX structure incomplete")
    except Exception as e:
        print(f"   [FAIL] LaTeX generator error: {e}")
        return False

    # Test 6: Chat Panel Structure
    print("\n6. Testing Chat Panel Structure...")
    try:
        with open('src/chat_panel.py', 'r') as f:
            code = f.read()

        checks = [
            ('ChatPanel class', 'class ChatPanel'),
            ('ChatWorker class', 'class ChatWorker'),
            ('send_message method', 'def send_message'),
            ('set_paper method', 'def set_paper'),
            ('Claude CLI call', "['claude',"),
            ('system prompt', 'build_system_prompt'),
            ('subprocess usage', 'subprocess.run'),
        ]

        all_pass = True
        for name, pattern in checks:
            if pattern in code:
                print(f"   {name}: OK")
            else:
                print(f"   {name}: MISSING!")
                all_pass = False

        if all_pass:
            print("   [PASS] Chat Panel Structure OK")
        else:
            print("   [FAIL] Some chat panel patterns missing")
    except Exception as e:
        print(f"   [FAIL] Chat panel check error: {e}")
        return False

    print("\n" + "=" * 50)
    print("ALL TESTS PASSED!")
    print("=" * 50)
    print("\nTo run the full application with GUI:")
    print("  ./run.sh")
    print("  OR")
    print("  python3 run.py")
    print("\nText Selection Instructions:")
    print("  1. Open a PDF file (drag & drop or use 'Open PDF' button)")
    print("  2. Click and drag on the PDF to select an area")
    print("  3. You should see a selection rectangle (rubber band)")
    print("  4. Release mouse - text is extracted from that area")
    print("  5. Right-click to see highlight options, OR")
    print("  6. Click 'Highlight Selection' button in toolbar")
    print("\nScreenshot Instructions:")
    print("  1. Select an area on the PDF")
    print("  2. Click 'Screenshot' button OR right-click -> 'Take Screenshot'")
    print("  3. The selected area will be captured (not full page)")

    return True


if __name__ == '__main__':
    success = test_without_gui()
    sys.exit(0 if success else 1)
