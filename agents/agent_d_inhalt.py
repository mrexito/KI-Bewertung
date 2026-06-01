"""Agent D – Inhalts-Agent (Phase 4: optimierter Prompt)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agents.basis import BasisAgent
from agents.prompts import PROMPT_D_INHALT
from config.models import DokumentInput

class InhaltsAgent(BasisAgent):
    @property
    def name(self): return "agent_d_inhalt"
    @property
    def kriterium(self): return "Kriterium 4: Inhaltliche Qualität und Argumentation"
    @property
    def system_prompt(self): return PROMPT_D_INHALT
    def _erstelle_user_prompt(self, dokument):
        text = self._truncate_text(dokument.volltext)
        return f"Bewerte die inhaltliche Qualität und Argumentation dieser Studienarbeit.\n\nDatei: {dokument.dateiname} | Seiten: {dokument.seitenzahl}\n\n--- TEXT ---\n{text}\n--- ENDE ---"
