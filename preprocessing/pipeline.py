"""
Preprocessing-Pipeline: Kombiniert Extraktion und Segmentierung.
Erzeugt ein vollständiges DokumentInput-Objekt für die Agenten.
"""

import logging
import re
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.models import DokumentInput, TextSegment
from preprocessing.extraktion import TextExtraktor, ExtractionError
from preprocessing.segmentierung import TextSegmentierer

logger = logging.getLogger(__name__)


class PreprocessingPipeline:
    """
    Vollständige Vorverarbeitung einer Studienarbeit:
    1. Datei einlesen und Text extrahieren
    2. Formatierungsartefakte bereinigen
    3. Text in logische Abschnitte segmentieren
    4. DokumentInput-Objekt erstellen
    """

    def __init__(self, dateipfad: str | Path):
        self.dateipfad = Path(dateipfad)

    def verarbeite(self) -> DokumentInput:
        """
        Führt die gesamte Preprocessing-Pipeline aus.
        
        Returns:
            DokumentInput-Objekt bereit für die Agenten
        """
        logger.info(f"Starte Preprocessing: {self.dateipfad.name}")

        # Schritt 1: Extraktion
        extraktor = TextExtraktor(self.dateipfad)
        rohdaten = extraktor.extrahiere()
        logger.info(
            f"Extraktion: {rohdaten['seitenzahl']} Seiten, "
            f"{len(rohdaten['volltext'])} Zeichen"
        )

        # Schritt 2: Bereinigung
        volltext_clean = self._bereinige(rohdaten["volltext"])
        seiten_clean = [self._bereinige(s) for s in rohdaten["seiten"]]
        logger.info(
            f"Bereinigung: {len(volltext_clean)} Zeichen "
            f"(vorher: {len(rohdaten['volltext'])})"
        )

        # Schritt 3: Segmentierung
        segmentierer = TextSegmentierer(volltext_clean, seiten_clean)
        segmente = segmentierer.segmentiere()

        # Zusatzinfos extrahieren
        literaturverz = segmentierer.extrahiere_literaturverzeichnis()
        abb_tab = segmentierer.extrahiere_abbildungen_tabellen()

        # Schritt 4: DokumentInput zusammenbauen
        metadaten = rohdaten.get("metadaten", {})
        metadaten["hat_literaturverzeichnis"] = literaturverz is not None
        metadaten["abbildungen_referenziert"] = len(abb_tab["abbildungen"])
        metadaten["tabellen_referenziert"] = len(abb_tab["tabellen"])

        if literaturverz:
            metadaten["literaturverzeichnis_text"] = literaturverz
        metadaten["abbildungen_tabellen"] = abb_tab

        dokument = DokumentInput(
            dateiname=self.dateipfad.name,
            format=extraktor.format,
            volltext=volltext_clean,
            segmente=segmente,
            seitenzahl=rohdaten["seitenzahl"],
            metadaten=metadaten,
        )

        logger.info(
            f"Preprocessing abgeschlossen: {dokument.dateiname} – "
            f"{dokument.seitenzahl} Seiten, {len(dokument.segmente)} Segmente"
        )
        return dokument

    def _bereinige(self, text: str) -> str:
        """
        Bereinigt den extrahierten Text von Formatierungsartefakten.
        """
        if not text:
            return ""

        # Mehrfache Leerzeichen reduzieren
        text = re.sub(r"[ \t]+", " ", text)

        # Seitenumbruch-Artefakte entfernen (z.B. Kopf-/Fusszeilen)
        # Typisch: "Seite X von Y" oder Seitenzahlen
        text = re.sub(r"\n\s*Seite\s+\d+\s*(von\s+\d+)?\s*\n", "\n", text)
        text = re.sub(r"\n\s*\d+\s*\n(?=\n)", "\n", text)

        # BFH-spezifische Kopfzeile entfernen
        text = re.sub(
            r"Berner Fachhochschule.*?Applied Sciences\s*",
            "",
            text,
            flags=re.DOTALL
        )

        # Übermässige Zeilenumbrüche reduzieren
        text = re.sub(r"\n{4,}", "\n\n\n", text)

        # Bindestriche am Zeilenende (Silbentrennung) zusammenfügen
        text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)

        # Führende/nachfolgende Leerzeichen pro Zeile
        lines = [line.strip() for line in text.split("\n")]
        text = "\n".join(lines)

        # Führende/nachfolgende Leerzeichen gesamt
        text = text.strip()

        return text


# Convenience-Funktion
def verarbeite_dokument(dateipfad: str | Path) -> DokumentInput:
    """Shortcut für PreprocessingPipeline(pfad).verarbeite()"""
    return PreprocessingPipeline(dateipfad).verarbeite()
