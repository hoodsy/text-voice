import fitz  # pymupdf


class PDFParseError(Exception):
	"""Raised when PDF parsing fails."""

	pass


def extract_text_from_pdf(file_bytes: bytes) -> str:
	"""
	Extract text content from a PDF file.

	Args:
		file_bytes: Raw bytes of the PDF file

	Returns:
		Extracted text content as a string

	Raises:
		PDFParseError: If the PDF cannot be parsed
	"""
	try:
		doc = fitz.open(stream=file_bytes, filetype="pdf")
	except Exception as e:
		raise PDFParseError(f"Failed to open PDF: {e}") from e

	try:
		text_parts = []
		for page_num in range(len(doc)):
			page = doc[page_num]
			text = page.get_text()
			if text.strip():
				text_parts.append(text)

		if not text_parts:
			raise PDFParseError("PDF contains no extractable text")

		return "\n\n".join(text_parts)
	except PDFParseError:
		raise
	except Exception as e:
		raise PDFParseError(f"Failed to extract text from PDF: {e}") from e
	finally:
		doc.close()


def get_pdf_metadata(file_bytes: bytes) -> dict:
	"""
	Extract metadata from a PDF file.

	Args:
		file_bytes: Raw bytes of the PDF file

	Returns:
		Dictionary containing PDF metadata
	"""
	try:
		doc = fitz.open(stream=file_bytes, filetype="pdf")
		metadata = doc.metadata
		page_count = len(doc)
		doc.close()
		return {
			"title": metadata.get("title", ""),
			"author": metadata.get("author", ""),
			"subject": metadata.get("subject", ""),
			"page_count": page_count,
		}
	except Exception:
		return {}
