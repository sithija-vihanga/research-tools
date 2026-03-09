"""
LaTeX Summary Generator for Research Paper Reader
Generates a comprehensive LaTeX document from all database entries
"""

import os
import subprocess
import shutil
from datetime import datetime
from typing import Optional

from database import (
    PaperManager, HighlightManager, FactManager,
    ScreenshotManager, HIGHLIGHT_CATEGORIES
)

SUMMARY_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'summary')
SUMMARY_TEX = os.path.join(SUMMARY_DIR, 'research_summary.tex')
SUMMARY_PDF = os.path.join(SUMMARY_DIR, 'research_summary.pdf')


class LaTeXSummaryGenerator:
    """Generates LaTeX summary document from database"""

    def __init__(self):
        os.makedirs(SUMMARY_DIR, exist_ok=True)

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
            '<': r'\textless{}',
            '>': r'\textgreater{}',
        }
        for char, replacement in replacements.items():
            text = text.replace(char, replacement)
        return text

    def generate(self) -> str:
        """Generate the complete LaTeX document"""
        papers = PaperManager.get_all_papers()
        all_highlights = HighlightManager.get_all_highlights()
        all_screenshots = ScreenshotManager.get_all_screenshots()

        latex = self._generate_preamble()
        latex += self._generate_title_page()
        latex += self._generate_toc()

        # Generate chapter for each paper
        for paper in papers:
            latex += self._generate_paper_chapter(paper)

        # Summary statistics
        latex += self._generate_statistics(papers, all_highlights, all_screenshots)

        latex += r"\end{document}" + "\n"

        return latex

    def _generate_preamble(self) -> str:
        """Generate LaTeX preamble"""
        return r"""\documentclass[11pt,a4paper]{report}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage{geometry}
\usepackage{hyperref}
\usepackage{graphicx}
\usepackage{xcolor}
\usepackage{tcolorbox}
\usepackage{booktabs}
\usepackage{longtable}
\usepackage{fancyhdr}
\usepackage{titlesec}
\usepackage{parskip}

\geometry{margin=1in}
\hypersetup{colorlinks=true,linkcolor=blue,urlcolor=blue,citecolor=blue}

% Define colors for highlight categories
\definecolor{highlyrelevant}{HTML}{2ECC71}
\definecolor{contradicting}{HTML}{E74C3C}
\definecolor{important}{HTML}{F1C40F}
\definecolor{question}{HTML}{E91E63}
\definecolor{reference}{HTML}{3498DB}
\definecolor{methodology}{HTML}{9B59B6}

% Custom highlight box
\newtcolorbox{highlightbox}[2][]{
    colback=#2!10,
    colframe=#2,
    coltitle=white,
    fonttitle=\bfseries,
    title=#1,
    boxrule=1pt,
    arc=3pt,
    left=5pt,
    right=5pt,
    top=5pt,
    bottom=5pt
}

% Chapter and section formatting
\titleformat{\chapter}[display]
    {\normalfont\huge\bfseries\color{blue!70!black}}
    {\chaptertitlename\ \thechapter}{20pt}{\Huge}

\titleformat{\section}
    {\normalfont\Large\bfseries\color{blue!50!black}}
    {\thesection}{1em}{}

% Header/Footer
\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{\leftmark}
\fancyhead[R]{Research Summary}
\fancyfoot[C]{\thepage}
\renewcommand{\headrulewidth}{0.4pt}

"""

    def _generate_title_page(self) -> str:
        """Generate title page"""
        date = datetime.now().strftime("%B %d, %Y")
        return r"""
\begin{document}

\begin{titlepage}
    \centering
    \vspace*{2cm}

    {\Huge\bfseries Research Paper Summary\par}
    \vspace{1cm}
    {\Large Compiled Highlights and Notes\par}
    \vspace{2cm}

    {\large Compiled by: Sithija Vihanga Ranaraja\par}
    \vspace{0.5cm}
    {\large """ + date + r"""\par}

    \vfill

    {\normalsize Generated automatically by Research Paper Reader\par}
\end{titlepage}

"""

    def _generate_toc(self) -> str:
        """Generate table of contents"""
        return r"""
\tableofcontents
\newpage

"""

    def _generate_paper_chapter(self, paper: dict) -> str:
        """Generate a chapter for a single paper"""
        paper_id = paper['id']
        title = self.escape_latex(paper.get('title', 'Untitled Paper'))
        authors = self.escape_latex(paper.get('authors', 'Unknown'))

        latex = f"\n\\chapter{{{title}}}\n\n"

        # Paper metadata
        latex += r"\section*{Paper Information}" + "\n"
        latex += r"\begin{tabular}{ll}" + "\n"
        latex += r"\toprule" + "\n"
        latex += f"\\textbf{{Authors}} & {authors} \\\\\n"

        if paper.get('journal'):
            latex += f"\\textbf{{Journal}} & {self.escape_latex(paper['journal'])} \\\\\n"
        if paper.get('publication_year'):
            latex += f"\\textbf{{Year}} & {paper['publication_year']} \\\\\n"
        if paper.get('doi'):
            latex += f"\\textbf{{DOI}} & {self.escape_latex(paper['doi'])} \\\\\n"
        if paper.get('citation_count'):
            citation_date = paper.get('citation_date', 'N/A')
            latex += f"\\textbf{{Citations}} & {paper['citation_count']} (as of {self.escape_latex(citation_date)}) \\\\\n"

        latex += r"\bottomrule" + "\n"
        latex += r"\end{tabular}" + "\n\n"

        # My suggestions/notes
        if paper.get('suggestions'):
            latex += r"\section{My Suggestions \& Notes}" + "\n"
            latex += self.escape_latex(paper['suggestions']) + "\n\n"

        # Highlights by category
        highlights = HighlightManager.get_highlights_by_paper(paper_id)
        if highlights:
            latex += r"\section{Highlighted Sections}" + "\n"

            # Group by category
            by_category = {}
            for h in highlights:
                cat = h.get('category', 'important')
                if cat not in by_category:
                    by_category[cat] = []
                by_category[cat].append(h)

            for cat, cat_highlights in by_category.items():
                cat_info = HIGHLIGHT_CATEGORIES.get(cat, {'name': cat, 'color': '#888888'})
                cat_name = cat_info['name']
                color_name = cat.replace('_', '')

                latex += f"\n\\subsection{{{cat_name}}}\n"

                for h in cat_highlights:
                    page = h.get('page_number', 0) + 1
                    text = self.escape_latex(h.get('highlighted_text', ''))
                    explanation = self.escape_latex(h.get('explanation', ''))

                    latex += f"\\begin{{highlightbox}}[Page {page}]{{{color_name}}}\n"
                    latex += f"{text}\n"
                    if explanation:
                        latex += f"\n\\textit{{Note: {explanation}}}\n"
                    latex += r"\end{highlightbox}" + "\n\n"

        # Screenshots
        screenshots = ScreenshotManager.get_screenshots_by_paper(paper_id)
        if screenshots:
            latex += r"\section{Captured Figures}" + "\n"

            for s in screenshots:
                img_path = s.get('image_path', '')
                if os.path.exists(img_path):
                    # Copy image to summary directory
                    img_name = os.path.basename(img_path)
                    dest_path = os.path.join(SUMMARY_DIR, img_name)
                    if not os.path.exists(dest_path):
                        shutil.copy2(img_path, dest_path)

                    page = s.get('page_number', 0) + 1
                    desc = self.escape_latex(s.get('description', ''))

                    latex += r"\begin{figure}[htbp]" + "\n"
                    latex += r"\centering" + "\n"
                    latex += f"\\includegraphics[width=0.8\\textwidth]{{{img_name}}}\n"
                    if desc:
                        latex += f"\\caption{{{desc} (Page {page})}}\n"
                    else:
                        latex += f"\\caption{{Figure from Page {page}}}\n"
                    latex += r"\end{figure}" + "\n\n"

        # References
        if paper.get('references_text'):
            latex += r"\section{References from Paper}" + "\n"
            latex += r"\begin{small}" + "\n"
            latex += self.escape_latex(paper['references_text']) + "\n"
            latex += r"\end{small}" + "\n\n"

        latex += r"\newpage" + "\n"

        return latex

    def _generate_statistics(self, papers: list, highlights: list, screenshots: list) -> str:
        """Generate statistics chapter"""
        latex = r"\chapter{Summary Statistics}" + "\n\n"

        latex += r"\section{Overview}" + "\n"
        latex += r"\begin{tabular}{lr}" + "\n"
        latex += r"\toprule" + "\n"
        latex += f"\\textbf{{Total Papers}} & {len(papers)} \\\\\n"
        latex += f"\\textbf{{Total Highlights}} & {len(highlights)} \\\\\n"
        latex += f"\\textbf{{Total Screenshots}} & {len(screenshots)} \\\\\n"
        latex += r"\bottomrule" + "\n"
        latex += r"\end{tabular}" + "\n\n"

        # Highlights by category
        if highlights:
            latex += r"\section{Highlights by Category}" + "\n"
            latex += r"\begin{tabular}{lr}" + "\n"
            latex += r"\toprule" + "\n"

            category_counts = {}
            for h in highlights:
                cat = h.get('category', 'unknown')
                category_counts[cat] = category_counts.get(cat, 0) + 1

            for cat, count in sorted(category_counts.items(), key=lambda x: -x[1]):
                cat_info = HIGHLIGHT_CATEGORIES.get(cat, {'name': cat})
                latex += f"\\textbf{{{cat_info['name']}}} & {count} \\\\\n"

            latex += r"\bottomrule" + "\n"
            latex += r"\end{tabular}" + "\n\n"

        return latex

    def save_and_compile(self) -> Optional[str]:
        """Generate, save, and compile the LaTeX document"""
        # Generate LaTeX
        latex_content = self.generate()

        # Save .tex file
        with open(SUMMARY_TEX, 'w', encoding='utf-8') as f:
            f.write(latex_content)

        # Try to compile to PDF
        pdf_path = self.compile_pdf()

        return pdf_path

    def compile_pdf(self) -> Optional[str]:
        """Compile LaTeX to PDF"""
        try:
            # Run pdflatex twice for TOC
            for _ in range(2):
                result = subprocess.run(
                    ['pdflatex', '-interaction=nonstopmode', '-output-directory', SUMMARY_DIR, SUMMARY_TEX],
                    capture_output=True,
                    text=True,
                    timeout=120,
                    cwd=SUMMARY_DIR
                )

            if os.path.exists(SUMMARY_PDF):
                return SUMMARY_PDF

        except (subprocess.TimeoutExpired, FileNotFoundError) as e:
            print(f"PDF compilation failed: {e}")

        return None

    def get_tex_path(self) -> str:
        """Get path to .tex file"""
        return SUMMARY_TEX

    def get_pdf_path(self) -> Optional[str]:
        """Get path to PDF if it exists"""
        if os.path.exists(SUMMARY_PDF):
            return SUMMARY_PDF
        return None


def update_summary():
    """Update the LaTeX summary document"""
    generator = LaTeXSummaryGenerator()
    return generator.save_and_compile()
