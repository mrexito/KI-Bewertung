"""
Preprocessing-Modul: Segmentierung des Textes in logische Abschnitte.
Erkennt akademische Strukturelemente wie Einleitung, Hauptteil, Fazit etc.
"""

import re
import logging
from typing import Optional

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.models import TextSegment

logger = logging.getLogger(__name__)


# Bekannte Abschnittsnamen in wissenschaftlichen Arbeiten (DE + EN)
ABSCHNITTSMUSTER = {
    "titelseite": [
        r"^titelseite$", r"^title\s*page$",
    ],
    "abstract": [
        r"^abstract$", r"^zusammenfassung$", r"^kurzfassung$",
    ],
    "inhaltsverzeichnis": [
        r"^inhaltsverzeichnis$", r"^table\s*of\s*contents$", r"^inhalt$",
    ],
    "abbildungsverzeichnis": [
        r"^abbildungsverzeichnis$", r"^list\s*of\s*figures$",
    ],
    "tabellenverzeichnis": [
        r"^tabellenverzeichnis$", r"^list\s*of\s*tables$",
    ],
    "abkuerzungsverzeichnis": [
        r"^abkürzungsverzeichnis$", r"^abkuerzungsverzeichnis$",
        r"^list\s*of\s*abbreviations$",
    ],
    "einleitung": [
        r"^(\d+[\.\)]?\s*)?einleitung$", r"^(\d+[\.\)]?\s*)?introduction$",
        r"^(\d+[\.\)]?\s*)?einführung$",
    ],
    "problemstellung": [
        r"^(\d+[\.\)]?\s*)?problemstellung$",
        r"^(\d+[\.\)]?\s*)?problem\s*statement$",
        r"^(\d+[\.\)]?\s*)?ausgangslage$",
    ],
    "forschungsfrage": [
        r"^(\d+[\.\)]?\s*)?forschungsfrage[n]?$",
        r"^(\d+[\.\)]?\s*)?research\s*question[s]?$",
    ],
    "theorie": [
        r"^(\d+[\.\)]?\s*)?theoretische[r]?\s*(rahmen|grundlagen|hintergrund)$",
        r"^(\d+[\.\)]?\s*)?theoretical\s*(framework|background)$",
        r"^(\d+[\.\)]?\s*)?grundlagen$",
        r"^(\d+[\.\)]?\s*)?literatur(übersicht|review)$",
        r"^(\d+[\.\)]?\s*)?stand\s*der\s*forschung$",
    ],
    "methodik": [
        r"^(\d+[\.\)]?\s*)?methodik$", r"^(\d+[\.\)]?\s*)?methode[n]?$",
        r"^(\d+[\.\)]?\s*)?methodology$", r"^(\d+[\.\)]?\s*)?method[s]?$",
        r"^(\d+[\.\)]?\s*)?vorgehen$",
        r"^(\d+[\.\)]?\s*)?forschungsdesign$",
    ],
    "hauptteil": [
        r"^(\d+[\.\)]?\s*)?hauptteil$",
        r"^(\d+[\.\)]?\s*)?ergebnisse$", r"^(\d+[\.\)]?\s*)?results$",
        r"^(\d+[\.\)]?\s*)?analyse$", r"^(\d+[\.\)]?\s*)?analysis$",
        r"^(\d+[\.\)]?\s*)?umsetzung$", r"^(\d+[\.\)]?\s*)?implementierung$",
        r"^(\d+[\.\)]?\s*)?implementation$",
    ],
    "diskussion": [
        r"^(\d+[\.\)]?\s*)?diskussion$", r"^(\d+[\.\)]?\s*)?discussion$",
    ],
    "fazit": [
        r"^(\d+[\.\)]?\s*)?fazit$", r"^(\d+[\.\)]?\s*)?schluss(folgerung(en)?)?$",
        r"^(\d+[\.\)]?\s*)?conclusion[s]?$",
        r"^(\d+[\.\)]?\s*)?zusammenfassung\s*und\s*ausblick$",
        r"^(\d+[\.\)]?\s*)?ausblick$",
    ],
    "literaturverzeichnis": [
        r"^literaturverzeichnis$", r"^quellenverzeichnis$",
        r"^referenzen$", r"^references$", r"^bibliography$",
        r"^literatur$", r"^quellen$",
    ],
    "anhang": [
        r"^anhang$", r"^anhänge$", r"^appendix$", r"^appendices$",
    ],
}


class TextSegmentierer:
    """
    Segmentiert extrahierten Text in logische akademische Abschnitte.
    
    Strategie:
    1. Erkennung von Überschriften anhand typischer Muster
    2. Zuordnung zu bekannten akademischen Abschnittstypen
    3. Fallback: Segmentierung anhand von Absatzstruktur
    """

    def __init__(self, volltext: str, seiten: Optional[list[str]] = None):
        self.volltext = volltext
        self.seiten = seiten or []

    def segmentiere(self) -> list[TextSegment]:
        """
        Hauptmethode: Segmentiert den Text in logische Abschnitte.
        
        Returns:
            Liste von TextSegment-Objekten
        """
        # Schritt 1: Überschriften erkennen
        ueberschriften = self._erkenne_ueberschriften()

        if len(ueberschriften) < 2:
            logger.warning(
                "Weniger als 2 Überschriften erkannt. "
                "Verwende Fallback-Segmentierung."
            )
            return self._fallback_segmentierung()

        # Schritt 2: Text zwischen Überschriften extrahieren
        segmente = []
        zeilen = self.volltext.split("\n")

        for i, (zeile_idx, titel, kategorie) in enumerate(ueberschriften):
            # Ende des Abschnitts: nächste Überschrift oder Textende
            if i + 1 < len(ueberschriften):
                ende_idx = ueberschriften[i + 1][0]
            else:
                ende_idx = len(zeilen)

            inhalt_zeilen = zeilen[zeile_idx + 1: ende_idx]
            inhalt = "\n".join(inhalt_zeilen).strip()

            if inhalt:  # Nur nicht-leere Abschnitte
                segmente.append(TextSegment(
                    titel=titel,
                    inhalt=inhalt,
                ))

        logger.info(f"Segmentierung: {len(segmente)} Abschnitte erkannt")
        for seg in segmente:
            logger.debug(f"  - {seg.titel}: {len(seg.inhalt)} Zeichen")

        return segmente

    def _erkenne_ueberschriften(self) -> list[tuple[int, str, str]]:
        """
        Erkennt Überschriften im Text.
        
        Returns:
            Liste von (zeilen_index, titel_text, kategorie)
        """
        zeilen = self.volltext.split("\n")
        ueberschriften = []

        for i, zeile in enumerate(zeilen):
            zeile_clean = zeile.strip()
            if not zeile_clean:
                continue

            # Prüfe ob die Zeile eine bekannte Überschrift ist
            kategorie = self._klassifiziere_ueberschrift(zeile_clean)
            if kategorie:
                ueberschriften.append((i, zeile_clean, kategorie))
                continue

            # Heuristik: Nummerierte Überschriften (z.B. "1.2 Methodik")
            if self._ist_nummerierte_ueberschrift(zeile_clean):
                ueberschriften.append((i, zeile_clean, "kapitel"))

        return ueberschriften

    def _klassifiziere_ueberschrift(self, zeile: str) -> Optional[str]:
        """Prüft ob eine Zeile einem bekannten Abschnittsmuster entspricht."""
        zeile_lower = zeile.lower().strip()
        
        # Nummerierung entfernen für den Vergleich
        zeile_ohne_num = re.sub(r"^\d+[\.\)]\s*", "", zeile_lower).strip()

        for kategorie, muster_liste in ABSCHNITTSMUSTER.items():
            for muster in muster_liste:
                if re.match(muster, zeile_lower, re.IGNORECASE):
                    return kategorie
                if re.match(muster, zeile_ohne_num, re.IGNORECASE):
                    return kategorie

        return None

    def _ist_nummerierte_ueberschrift(self, zeile: str) -> bool:
        """
        Erkennt nummerierte Überschriften wie "1.2 Methodik" oder "3.1.1 Ergebnisse".
        Heuristik: Kurz, beginnt mit Nummer, kein Punkt am Ende.
        """
        if len(zeile) > 100:
            return False
        if zeile.endswith(".") and not re.match(r"^\d+\.", zeile):
            return False

        # Muster: "1.", "1.2", "1.2.3" gefolgt von Text
        match = re.match(
            r"^(\d+\.)+\s+[A-ZÄÖÜ]",
            zeile
        )
        if match and len(zeile.split()) <= 10:
            return True

        # Muster: "1)" oder "1." am Anfang
        match = re.match(
            r"^\d+[\.\)]\s+[A-ZÄÖÜ]",
            zeile
        )
        if match and len(zeile.split()) <= 8:
            return True

        return False

    def _fallback_segmentierung(self) -> list[TextSegment]:
        """
        Fallback wenn keine Überschriften erkannt werden.
        Teilt nach Seitenumbrüchen oder grossen Absatzlücken.
        """
        if self.seiten and len(self.seiten) > 1:
            # Seitenbasierte Segmentierung
            segmente = []
            for i, seite in enumerate(self.seiten):
                if seite.strip():
                    segmente.append(TextSegment(
                        titel=f"Seite {i + 1}",
                        inhalt=seite.strip(),
                        seite_von=i + 1,
                        seite_bis=i + 1,
                    ))
            return segmente

        # Letzter Fallback: Gesamttext als ein Segment
        return [TextSegment(
            titel="Gesamttext",
            inhalt=self.volltext,
        )]

    def extrahiere_literaturverzeichnis(self) -> Optional[str]:
        """
        Extrahiert das Literaturverzeichnis als separaten Textblock.
        Wichtig für Agent E (Zitations-Agent).
        """
        muster = [
            r"(?i)(literaturverzeichnis|quellenverzeichnis|referenzen|"
            r"references|bibliography|literatur|quellen)\s*\n",
        ]

        for pattern in muster:
            match = re.search(pattern, self.volltext)
            if match:
                start = match.start()
                # Literaturverzeichnis geht bis zum Anhang oder Textende
                anhang_match = re.search(
                    r"(?i)\n\s*(anhang|appendix|anhänge|appendices)\s*\n",
                    self.volltext[start + len(match.group()):]
                )
                if anhang_match:
                    ende = start + len(match.group()) + anhang_match.start()
                else:
                    ende = len(self.volltext)

                return self.volltext[start:ende].strip()

        return None

    def extrahiere_abbildungen_tabellen(self) -> dict:
        """
        Erkennt Referenzen auf Abbildungen und Tabellen im Text.
        Wichtig für Agent F (Layout-Agent).
        
        Returns:
            dict mit "abbildungen" und "tabellen" Listen
        """
        abbildungen = []
        tabellen = []

        # Abbildungsreferenzen
        abb_muster = re.findall(
            r"(?i)(abbildung|abb\.|figure|fig\.)\s*(\d+)",
            self.volltext
        )
        for _, num in abb_muster:
            if num not in [a["nummer"] for a in abbildungen]:
                abbildungen.append({"nummer": num, "referenziert": True})

        # Tabellenreferenzen
        tab_muster = re.findall(
            r"(?i)(tabelle|tab\.|table)\s*(\d+)",
            self.volltext
        )
        for _, num in tab_muster:
            if num not in [t["nummer"] for t in tabellen]:
                tabellen.append({"nummer": num, "referenziert": True})

        return {
            "abbildungen": abbildungen,
            "tabellen": tabellen,
        }
