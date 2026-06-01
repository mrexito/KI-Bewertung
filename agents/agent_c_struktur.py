"""Agent C – Struktur-Agent (Phase 4: optimierter Prompt)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agents.basis import BasisAgent
from agents.prompts import PROMPT_C_STRUKTUR
from config.models import DokumentInput

class StrukturAgent(BasisAgent):
    @property
    def name(self): return "agent_c_struktur"
    @property
    def kriterium(self): return "Kriterium 3: Struktur und Aufbau"
    @property
    def system_prompt(self): return PROMPT_C_STRUKTUR
    def _erstelle_user_prompt(self, dokument):
        segment_info = ""
        if dokument.segmente:
            segment_info = "Erkannte Abschnitte:\n" + "\n".join(
                f"  {i+1}. {s.titel} ({len(s.inhalt)} Zeichen)" for i, s in enumerate(dokument.segmente)
            ) + "\n\n"
        text = self._truncate_text(dokument.volltext)
        return f"Prüfe die Struktur dieser Studienarbeit gegen das akademische Schema.\n\nDatei: {dokument.dateiname} | Seiten: {dokument.seitenzahl}\n\n{segment_info}--- TEXT ---\n{text}\n--- ENDE ---"
