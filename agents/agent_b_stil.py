"""Agent B – Stil-Agent (Phase 4: optimierter Prompt)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agents.basis import BasisAgent
from agents.prompts import PROMPT_B_STIL
from config.models import DokumentInput

class StilAgent(BasisAgent):
    @property
    def name(self): return "agent_b_stil"
    @property
    def kriterium(self): return "Kriterium 2: Stil, Kohärenz und Lesbarkeit"
    @property
    def system_prompt(self): return PROMPT_B_STIL
    def _erstelle_user_prompt(self, dokument):
        text = self._truncate_text(dokument.volltext)
        return f"Analysiere Stil, Kohärenz und Lesbarkeit dieser Studienarbeit.\n\nDatei: {dokument.dateiname} | Seiten: {dokument.seitenzahl}\n\n--- TEXT ---\n{text}\n--- ENDE ---"
