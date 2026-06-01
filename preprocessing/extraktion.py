"""
Input-Modul: Textextraktion aus PDF- und DOCX-Dateien.
Validiert das Dateiformat und extrahiert den Rohtext seitenweise.
"""

import logging
from pathlib import Path
from typing import Optional

from pypdf import PdfReader
import pdfplumber
from docx import Document

logger = logging.getLogger(__name__)


class ExtractionError(Exception):
    """Fehler bei der Textextraktion."""
    pass


class TextExtraktor:
    """Extrahiert Text aus PDF- und DOCX-Dateien."""

    SUPPORTED_FORMATS = {".pdf", ".docx"}

    def __init__(self, dateipfad: str | Path):
        self.dateipfad = Path(dateipfad)
        self._validate()

    def _validate(self):
        """Prüft ob die Datei existiert und ein unterstütztes Format hat."""
        if not self.dateipfad.exists():
            raise ExtractionError(f"Datei nicht gefunden: {self.dateipfad}")
        if self.dateipfad.suffix.lower() not in self.SUPPORTED_FORMATS:
            raise ExtractionError(
                f"Nicht unterstütztes Format: {self.dateipfad.suffix}. "
                f"Unterstützt: {self.SUPPORTED_FORMATS}"
            )

    @property
    def format(self) -> str:
        return self.dateipfad.suffix.lower().lstrip(".")

    def extrahiere(self) -> dict:
        """
        Hauptmethode: Extrahiert den gesamten Text.
        
        Returns:
            dict mit Schlüsseln:
                - volltext: str (gesamter Text)
                - seiten: list[str] (Text pro Seite)
                - seitenzahl: int
                - metadaten: dict
        """
        if self.format == "pdf":
            return self._extrahiere_pdf()
        elif self.format == "docx":
            return self._extrahiere_docx()
        else:
            raise ExtractionError(f"Unbekanntes Format: {self.format}")

    def _extrahiere_pdf(self) -> dict:
        """Extrahiert Text aus PDF mit Fallback-Strategie."""
        seiten = []
        metadaten = {}

        # Versuch 1: pypdf (schnell, gut für Text-PDFs)
        try:
            reader = PdfReader(str(self.dateipfad))
            metadaten = {
                k: str(v) for k, v in (reader.metadata or {}).items()
                if v is not None
            }

            for i, page in enumerate(reader.pages):
                text = page.extract_text() or ""
                seiten.append(text.strip())

            # Prüfe ob pypdf genug Text extrahiert hat
            gesamttext = "\n\n".join(seiten)
            if len(gesamttext.strip()) > 100:
                logger.info(
                    f"pypdf: {len(reader.pages)} Seiten, "
                    f"{len(gesamttext)} Zeichen extrahiert"
                )
                return {
                    "volltext": gesamttext,
                    "seiten": seiten,
                    "seitenzahl": len(reader.pages),
                    "metadaten": metadaten,
                }
        except Exception as e:
            logger.warning(f"pypdf fehlgeschlagen: {e}")

        # Versuch 2: pdfplumber (besser bei komplexen Layouts)
        logger.info("Fallback auf pdfplumber...")
        seiten = []
        try:
            with pdfplumber.open(str(self.dateipfad)) as pdf:
                for page in pdf.pages:
                    text = page.extract_text() or ""
                    seiten.append(text.strip())

                gesamttext = "\n\n".join(seiten)
                logger.info(
                    f"pdfplumber: {len(pdf.pages)} Seiten, "
                    f"{len(gesamttext)} Zeichen extrahiert"
                )
                return {
                    "volltext": gesamttext,
                    "seiten": seiten,
                    "seitenzahl": len(pdf.pages),
                    "metadaten": metadaten,
                }
        except Exception as e:
            raise ExtractionError(f"PDF-Extraktion fehlgeschlagen: {e}")

    def _extrahiere_docx(self) -> dict:
        """Extrahiert Text aus DOCX-Dateien."""
        try:
            doc = Document(str(self.dateipfad))

            # Absätze extrahieren
            absaetze = []
            for para in doc.paragraphs:
                if para.text.strip():
                    absaetze.append(para.text.strip())

            # Tabellen extrahieren
            tabellen_texte = []
            for i, table in enumerate(doc.tables):
                zeilen = []
                for row in table.rows:
                    zellen = [cell.text.strip() for cell in row.cells]
                    zeilen.append(" | ".join(zellen))
                tabellen_texte.append(
                    f"[Tabelle {i + 1}]\n" + "\n".join(zeilen)
                )

            volltext = "\n\n".join(absaetze)
            if tabellen_texte:
                volltext += "\n\n" + "\n\n".join(tabellen_texte)

            # Metadaten
            metadaten = {}
            if doc.core_properties:
                props = doc.core_properties
                if props.title:
                    metadaten["title"] = props.title
                if props.author:
                    metadaten["author"] = props.author
                if props.created:
                    metadaten["created"] = str(props.created)

            logger.info(
                f"DOCX: {len(absaetze)} Absätze, "
                f"{len(doc.tables)} Tabellen, "
                f"{len(volltext)} Zeichen extrahiert"
            )

            return {
                "volltext": volltext,
                "seiten": absaetze,  # Bei DOCX: Absätze statt Seiten
                "seitenzahl": len(absaetze),  # Approximation
                "metadaten": metadaten,
            }
        except Exception as e:
            raise ExtractionError(f"DOCX-Extraktion fehlgeschlagen: {e}")
