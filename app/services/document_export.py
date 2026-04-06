"""Word document export using python-docx.

Generates a professionally formatted clinical protocol Word document
following ICH M11 structure with proper headers, footers, and formatting.
"""

from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor
from docx.oxml.ns import qn
from loguru import logger

from app.config import settings
from app.models.protocol import ProtocolDocument, ProtocolSection


class DocumentExporter:
    """Generates formatted Word documents from ProtocolDocument."""

    FONT_NAME = "Times New Roman"
    TITLE_SIZE = Pt(18)
    HEADING1_SIZE = Pt(14)
    HEADING2_SIZE = Pt(12)
    BODY_SIZE = Pt(11)
    HEADER_COLOR = RGBColor(0, 51, 102)

    def export(self, protocol: ProtocolDocument, output_path: Path | None = None) -> Path:
        """Export protocol to a Word document. Returns the file path."""
        if output_path is None:
            output_dir = settings.output_dir
            output_dir.mkdir(parents=True, exist_ok=True)
            filename = f"{protocol.protocol_id}_v{protocol.version}.docx"
            output_path = output_dir / filename

        output_path.parent.mkdir(parents=True, exist_ok=True)

        doc = Document()
        self._setup_styles(doc)
        self._add_header_footer(doc, protocol)
        self._build_document(doc, protocol)

        doc.save(str(output_path))
        logger.info(f"Protocol exported to {output_path}")
        return output_path

    def _setup_styles(self, doc: Document):
        """Configure document styles."""
        style = doc.styles["Normal"]
        font = style.font
        font.name = self.FONT_NAME
        font.size = self.BODY_SIZE

        paragraph_format = style.paragraph_format
        paragraph_format.space_after = Pt(6)
        paragraph_format.line_spacing = 1.15

        # Heading 1 style
        h1 = doc.styles["Heading 1"]
        h1.font.name = self.FONT_NAME
        h1.font.size = self.HEADING1_SIZE
        h1.font.bold = True
        h1.font.color.rgb = self.HEADER_COLOR
        h1.paragraph_format.space_before = Pt(18)
        h1.paragraph_format.space_after = Pt(6)

        # Heading 2 style
        h2 = doc.styles["Heading 2"]
        h2.font.name = self.FONT_NAME
        h2.font.size = self.HEADING2_SIZE
        h2.font.bold = True
        h2.font.color.rgb = self.HEADER_COLOR
        h2.paragraph_format.space_before = Pt(12)
        h2.paragraph_format.space_after = Pt(4)

    def _add_header_footer(self, doc: Document, protocol: ProtocolDocument):
        """Add header and footer to the document."""
        section = doc.sections[0]
        section.page_height = Inches(11)
        section.page_width = Inches(8.5)
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1.25)
        section.right_margin = Inches(1.25)

        # Header
        header = section.header
        header.is_linked_to_previous = False
        hp = header.paragraphs[0]
        hp.text = f"{protocol.protocol_id}  |  Version {protocol.version}  |  CONFIDENTIAL"
        hp.style.font.size = Pt(8)
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT

        # Footer with page numbers
        footer = section.footer
        footer.is_linked_to_previous = False
        fp = footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = fp.add_run("Page ")
        run.font.size = Pt(8)
        # Add page number field
        fld_char1 = self._make_element("w:fldChar", {"w:fldCharType": "begin"})
        run._r.append(fld_char1)
        instr = self._make_element("w:instrText")
        instr.text = " PAGE "
        run._r.append(instr)
        fld_char2 = self._make_element("w:fldChar", {"w:fldCharType": "end"})
        run._r.append(fld_char2)

    def _make_element(self, tag: str, attrs: dict | None = None):
        """Create an OPC XML element."""
        element = qn(tag)
        from lxml import etree
        el = etree.SubElement(etree.Element("dummy"), element)
        if attrs:
            for key, value in attrs.items():
                el.set(qn(key), value)
        return el

    def _build_document(self, doc: Document, protocol: ProtocolDocument):
        """Build all document sections."""
        for section in protocol.sections:
            self._add_section(doc, section, level=1)

    def _add_section(self, doc: Document, section: ProtocolSection, level: int):
        """Add a section with its content and subsections."""
        # Add heading
        heading_text = f"{section.number}. {section.title}" if level == 1 else f"{section.number} {section.title}"
        heading_level = min(level, 2)

        if section.number == "1" and level == 1:
            # Special formatting for title page
            self._add_title_page(doc, section)
            return

        doc.add_heading(heading_text, level=heading_level)

        # Add content paragraphs
        if section.content:
            for paragraph in section.content.split("\n"):
                stripped = paragraph.strip()
                if not stripped:
                    continue
                p = doc.add_paragraph()
                # Handle indented list items
                if stripped.startswith(("  ", "\t")) and (
                    stripped.lstrip().startswith(tuple(f"{i}." for i in range(1, 20)))
                    or stripped.lstrip().startswith("-")
                ):
                    p.style = doc.styles["List Number"] if stripped.lstrip()[0].isdigit() else doc.styles["List Bullet"]
                    p.text = stripped.lstrip().lstrip("0123456789.- ")
                else:
                    p.text = stripped

        # Add subsections
        for subsection in section.subsections:
            self._add_section(doc, subsection, level=2)

    def _add_title_page(self, doc: Document, section: ProtocolSection):
        """Create a formatted title page."""
        # Add vertical spacing
        for _ in range(3):
            doc.add_paragraph()

        # Title
        lines = section.content.split("\n")
        for line in lines:
            line = line.strip()
            if not line:
                continue

            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER

            if line.startswith("Protocol Title:"):
                run = p.add_run(line.replace("Protocol Title: ", ""))
                run.bold = True
                run.font.size = self.TITLE_SIZE
                run.font.color.rgb = self.HEADER_COLOR
            elif line.startswith("CONFIDENTIAL"):
                run = p.add_run(line)
                run.bold = True
                run.font.size = Pt(10)
                run.font.color.rgb = RGBColor(178, 34, 34)
            elif line.startswith("This document"):
                run = p.add_run(line)
                run.italic = True
                run.font.size = Pt(9)
            else:
                run = p.add_run(line)
                run.font.size = self.BODY_SIZE

        doc.add_page_break()
