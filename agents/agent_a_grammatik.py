"""Agent A – Grammatik-Agent (Phase 4: optimierter Prompt)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agents.basis import BasisAgent
from agents.prompts import PROMPT_A_GRAMMATIK
from config.models import DokumentInput

class GrammatikAgent(BasisAgent):
    @property
    def name(self): return "agent_a_grammatik"
    @property
    def kriterium(self): return "Kriterium 1: Sprache und Grammatik"
    @property
    def system_prompt(self): return PROMPT_A_GRAMMATIK
    def _erstelle_user_prompt(self, dokument):
        text = self._truncate_text(dokument.volltext)
        return f"Analysiere die Sprache und Grammatik dieser Studienarbeit.\n\nDatei: {dokument.dateiname} | Seiten: {dokument.seitenzahl}\n\n--- TEXT ---\n{text}\n--- ENDE ---"
