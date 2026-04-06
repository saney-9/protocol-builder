"""Tests for the Word document export."""

import pytest
from pathlib import Path
from app.services.document_export import DocumentExporter
from app.services.protocol_generator import ProtocolGenerator


class TestDocumentExporter:
    def setup_method(self):
        self.exporter = DocumentExporter()
        self.generator = ProtocolGenerator()

    def test_export_creates_file(self, sample_study_data, tmp_path):
        protocol = self.generator.generate(sample_study_data)
        output_path = tmp_path / "test_protocol.docx"
        result_path = self.exporter.export(protocol, output_path)
        assert result_path.exists()
        assert result_path.suffix == ".docx"

    def test_export_file_not_empty(self, sample_study_data, tmp_path):
        protocol = self.generator.generate(sample_study_data)
        output_path = tmp_path / "test_protocol.docx"
        result_path = self.exporter.export(protocol, output_path)
        assert result_path.stat().st_size > 0

    def test_export_default_path(self, sample_study_data):
        protocol = self.generator.generate(sample_study_data)
        result_path = self.exporter.export(protocol)
        assert result_path.exists()
        assert "SPONSOR-DRUGX-301" in result_path.name
        # Cleanup
        result_path.unlink(missing_ok=True)

    def test_export_contains_valid_docx(self, sample_study_data, tmp_path):
        import zipfile
        protocol = self.generator.generate(sample_study_data)
        output_path = tmp_path / "test_protocol.docx"
        result_path = self.exporter.export(protocol, output_path)
        # A docx is a valid ZIP file
        assert zipfile.is_zipfile(result_path)
