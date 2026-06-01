"""Agent F – Layout-Agent (Phase 4: optimierter Prompt)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agents.basis import BasisAgent
from agents.prompts import PROMPT_F_LAYOUT
from config.models import DokumentInput

class LayoutAgent(BasisAgent):
    @property
    def name(self): return "agent_f_layout"
    @property
    def kriterium(self): return "Kriterium 6: Layout und formelle Aspekte"
    @property
    def system_prompt(self): return PROMPT_F_LAYOUT
    def _erstelle_user_prompt(self, dokument):
        abb_tab = dokument.metadaten.get("abbildungen_tabellen", {})
        info = ""
        if abb_tab:
            abbs = abb_tab.get("abbildungen", [])
            tabs = abb_tab.get("tabellen", [])
            info = f"\nVoranalyse: {len(abbs)} Abbildung(en), {len(tabs)} Tabelle(n) im Text referenziert.\n"
        text = self._truncate_text(dokument.volltext)
        return f"Prüfe Layout und formelle Aspekte dieser Studienarbeit.\n\nDatei: {dokument.dateiname} | Seiten: {dokument.seitenzahl}\n{info}\n--- TEXT ---\n{text}\n--- ENDE ---"
