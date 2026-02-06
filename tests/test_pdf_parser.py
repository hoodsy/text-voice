import pytest

from app.services.pdf_parser import PDFParseError, extract_text_from_pdf


class TestPDFParser:
	def test_invalid_pdf_raises_error(self):
		invalid_bytes = b"This is not a PDF file"

		with pytest.raises(PDFParseError):
			extract_text_from_pdf(invalid_bytes)

	def test_empty_bytes_raises_error(self):
		with pytest.raises(PDFParseError):
			extract_text_from_pdf(b"")

	def test_corrupted_pdf_header_raises_error(self):
		# PDF-like header but corrupted content
		corrupted = b"%PDF-1.4\ncorrupted content"

		with pytest.raises(PDFParseError):
			extract_text_from_pdf(corrupted)
