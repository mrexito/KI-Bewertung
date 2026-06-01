"""Agent E – Zitations-Agent (Phase 4: optimierter Prompt)"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agents.basis import BasisAgent
from agents.prompts import PROMPT_E_ZITATION
from config.models import DokumentInput


class ZitationsAgent(BasisAgent):
    @property
    def name(self):
        return "agent_e_zitation"

    @property
    def kriterium(self):
        return "Kriterium 5: Quellen, Zitation und akademische Integrität"

    @property
    def system_prompt(self):
        return PROMPT_E_ZITATION

    def _erstelle_user_prompt(self, dokument):
        lit_verz = dokument.metadaten.get("literaturverzeichnis_text", "")
        zitationen = self._extrahiere_intext_zitationen(dokument.volltext)

        # Zitationsliste kürzen (max. 20 Einträge)
        zit_text = ""
        if zitationen:
            gekuerzt = zitationen[:20]
            items = "\n".join("  - " + z for z in gekuerzt)
            zit_text = "\nGefundene In-Text-Zitationen (" + str(len(zitationen)) + "):\n" + items
            if len(zitationen) > 20:
                zit_text += "\n  ... und " + str(len(zitationen) - 20) + " weitere"
            zit_text += "\n"

        # Literaturverzeichnis kürzen (max. 1500 Zeichen)
        lit_section = ""
        if lit_verz:
            if len(lit_verz) > 1500:
                lit_verz = lit_verz[:1500] + "\n[... Literaturverzeichnis gekürzt ...]"
            lit_section = "\n--- LITERATURVERZEICHNIS ---\n" + lit_verz + "\n--- ENDE LITERATURVERZEICHNIS ---\n"

        # Text stärker kürzen da Zusatzdaten Platz brauchen
        text = self._truncate_text(dokument.volltext, max_chars=2500)

        header = "Prüfe die Quellenarbeit und Zitationspraxis dieser Studienarbeit.\n\n"
        header += "Datei: " + dokument.dateiname + " | Seiten: " + str(dokument.seitenzahl) + "\n"
        return header + zit_text + lit_section + "\n--- TEXT ---\n" + text + "\n--- ENDE ---"

    def _extrahiere_intext_zitationen(self, text):
        """Extrahiert In-Text-Zitationen im APA-Stil."""
        zitationen = set()
        muster = [
            r"\(([A-ZÄÖÜ][\w\-]+(?:\s*(?:&|und|and)\s*[A-ZÄÖÜ][\w\-]+)*,?\s*\d{4}[a-z]?)\)",
            r"\(([A-ZÄÖÜ][\w\-]+\s*et\s*al\.?,?\s*\d{4}[a-z]?)\)",
            r"([A-ZÄÖÜ][\w\-]+(?:\s*(?:&|und|and)\s*[A-ZÄÖÜ][\w\-]+)*)\s*\(\d{4}[a-z]?\)",
        ]
        for pattern in muster:
            try:
                for match in re.findall(pattern, text):
                    clean = match.strip().rstrip(",")
                    if len(clean) > 3:
                        zitationen.add(clean)
            except re.error:
                continue
        return sorted(zitationen)
