"""PDF document export using fpdf2.

Generates a professionally formatted clinical protocol PDF document
following ICH M11 structure.
"""

from io import BytesIO
from pathlib import Path

from fpdf import FPDF
from loguru import logger

from app.config import settings
from app.models.protocol import ProtocolDocument, ProtocolSection


# DejaVu font directory (installed via fonts-dejavu-core in Docker)
_DEJAVU_DIR = "/usr/share/fonts/truetype/dejavu"


def _register_dejavu(pdf: FPDF) -> None:
    """Register DejaVu Sans (Unicode) with all style variants."""
    pdf.add_font("DejaVu", "", f"{_DEJAVU_DIR}/DejaVuSans.ttf", uni=True)
    pdf.add_font("DejaVu", "B", f"{_DEJAVU_DIR}/DejaVuSans-Bold.ttf", uni=True)
    # Oblique variants not shipped in fonts-dejavu-core; reuse regular/bold
    pdf.add_font("DejaVu", "I", f"{_DEJAVU_DIR}/DejaVuSans.ttf", uni=True)
    pdf.add_font("DejaVu", "BI", f"{_DEJAVU_DIR}/DejaVuSans-Bold.ttf", uni=True)


class _ProtocolPDF(FPDF):
    """Custom PDF with header/footer for protocol documents."""

    FONT = "DejaVu"

    def __init__(self, protocol_id: str, version: str):
        super().__init__()
        self._protocol_id = protocol_id
        self._version = version
        _register_dejavu(self)

    def header(self):
        self.set_font(self.FONT, "I", 8)
        self.cell(
            0, 5,
            f"{self._protocol_id}  |  Version {self._version}  |  CONFIDENTIAL",
            align="R",
        )
        self.ln(8)

    def footer(self):
        self.set_y(-15)
        self.set_font(self.FONT, "I", 8)
        self.cell(0, 10, f"Page {self.page_no()}/{{nb}}", align="C")


class PDFExporter:
    """Generates formatted PDF documents from ProtocolDocument."""

    HEADER_COLOR = (0, 51, 102)

    def export(self, protocol: ProtocolDocument, output_path: Path | None = None) -> Path:
        """Export protocol to PDF file. Returns the file path."""
        if output_path is None:
            output_dir = settings.output_dir
            output_dir.mkdir(parents=True, exist_ok=True)
            filename = f"{protocol.protocol_id}_v{protocol.version}.pdf"
            output_path = output_dir / filename

        output_path.parent.mkdir(parents=True, exist_ok=True)

        pdf = self._build_pdf(protocol)
        pdf.output(str(output_path))
        logger.info(f"Protocol PDF exported to {output_path}")
        return output_path

    def export_bytes(self, protocol: ProtocolDocument) -> bytes:
        """Export protocol to PDF and return raw bytes."""
        pdf = self._build_pdf(protocol)
        return pdf.output()

    def _build_pdf(self, protocol: ProtocolDocument) -> _ProtocolPDF:
        pdf = _ProtocolPDF(protocol.protocol_id, protocol.version)
        pdf.alias_nb_pages()
        pdf.set_auto_page_break(auto=True, margin=20)
        pdf.add_page()

        for section in protocol.sections:
            self._add_section(pdf, section, level=1)

        return pdf

    def _add_section(self, pdf: _ProtocolPDF, section: ProtocolSection, level: int):
        if section.number == "1" and level == 1:
            self._add_title_page(pdf, section)
            return

        # Heading
        if level == 1:
            pdf.set_font(pdf.FONT, "B", 14)
            heading = f"{section.number}. {section.title}"
        else:
            pdf.set_font(pdf.FONT, "B", 12)
            heading = f"{section.number} {section.title}"

        pdf.set_text_color(*self.HEADER_COLOR)
        pdf.ln(4)
        pdf.multi_cell(0, 7, heading)
        pdf.ln(2)

        # Body
        if section.content:
            pdf.set_font(pdf.FONT, "", 10)
            pdf.set_text_color(0, 0, 0)
            for para in section.content.split("\n"):
                stripped = para.strip()
                if not stripped:
                    pdf.ln(3)
                    continue
                pdf.multi_cell(0, 5, stripped)
                pdf.ln(1)

        for sub in section.subsections:
            self._add_section(pdf, sub, level=2)

    def _add_title_page(self, pdf: _ProtocolPDF, section: ProtocolSection):
        pdf.ln(40)
        lines = section.content.split("\n") if section.content else []
        for line in lines:
            line = line.strip()
            if not line:
                continue

            if line.startswith("Protocol Title:"):
                pdf.set_font(pdf.FONT, "B", 18)
                pdf.set_text_color(*self.HEADER_COLOR)
                pdf.multi_cell(0, 9, line.replace("Protocol Title: ", ""), align="C")
                pdf.ln(4)
            elif line.startswith("CONFIDENTIAL"):
                pdf.set_font(pdf.FONT, "B", 10)
                pdf.set_text_color(178, 34, 34)
                pdf.multi_cell(0, 6, line, align="C")
                pdf.ln(2)
            elif line.startswith("This document"):
                pdf.set_font(pdf.FONT, "I", 9)
                pdf.set_text_color(80, 80, 80)
                pdf.multi_cell(0, 5, line, align="C")
                pdf.ln(2)
            else:
                pdf.set_font(pdf.FONT, "", 11)
                pdf.set_text_color(0, 0, 0)
                pdf.multi_cell(0, 6, line, align="C")
                pdf.ln(1)

        pdf.add_page()
