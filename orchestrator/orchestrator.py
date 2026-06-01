"""
Agent G – Orchestrator-Agent
Zentraler Knoten: Triggerung, Überwachung, Konsolidierung, Feedbackbericht.

Aufgaben gemäss Feedback Herr Gimeno:
- Triggert und überwacht die 6 parallelen Spezialagenten (A–F)
- Sammelt alle Ergebnisse
- Führt finale Konsistenz-, Gewichtungs- und Priorisierungsprüfung durch
- Generiert strukturierten Feedbackbericht
- Handhabt Fehlerfälle und Reruns
"""

import json
import logging
import asyncio
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from typing import Optional

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from config.models import (
    DokumentInput, AgentErgebnis, Feedbackbericht, Bewertungsstufe
)
from config.settings import settings
from agents.basis import BasisAgent
from agents.agent_a_grammatik import GrammatikAgent
from agents.agent_b_stil import StilAgent
from agents.agent_c_struktur import StrukturAgent
from agents.agent_d_inhalt import InhaltsAgent
from agents.agent_e_zitation import ZitationsAgent
from agents.agent_f_layout import LayoutAgent

logger = logging.getLogger(__name__)


# Gewichtung der Kriterien für die Gesamtnote
KRITERIEN_GEWICHTUNG = {
    "agent_a_grammatik": 0.15,   # 15% Sprache & Grammatik
    "agent_b_stil": 0.15,       # 15% Stil & Kohärenz
    "agent_c_struktur": 0.15,   # 15% Struktur & Aufbau
    "agent_d_inhalt": 0.25,     # 25% Inhalt & Argumentation (höchste Gewichtung)
    "agent_e_zitation": 0.15,   # 15% Quellen & Zitation
    "agent_f_layout": 0.15,     # 15% Layout & Formelles
}

MAX_RETRIES = 3


class OrchestratorAgent:
    """
    Agent G: Orchestriert die 6 Spezialagenten und erstellt den Feedbackbericht.
    """

    def __init__(self, llm=None):
        """
        Args:
            llm: Optionale LLM-Instanz (wird an alle Agenten weitergegeben).
        """
        self.llm = llm
        self.agenten = self._erstelle_agenten()

    def _erstelle_agenten(self) -> list[BasisAgent]:
        """Erstellt Instanzen aller 6 Spezialagenten."""
        return [
            GrammatikAgent(llm=self.llm),
            StilAgent(llm=self.llm),
            StrukturAgent(llm=self.llm),
            InhaltsAgent(llm=self.llm),
            ZitationsAgent(llm=self.llm),
            LayoutAgent(llm=self.llm),
        ]

    def bewerte(self, dokument: DokumentInput) -> Feedbackbericht:
        """
        Hauptmethode: Führt die vollständige Bewertung durch.
        
        1. Triggert alle 6 Agenten parallel
        2. Sammelt Ergebnisse
        3. Führt Konsistenzprüfung durch
        4. Erstellt Feedbackbericht
        """
        logger.info(f"[Orchestrator] Starte Bewertung: {dokument.dateiname}")
        start_time = datetime.now()

        # Schritt 1: Parallele Ausführung der Agenten
        ergebnisse = self._fuehre_agenten_parallel_aus(dokument)
        logger.info(
            f"[Orchestrator] {len(ergebnisse)} von {len(self.agenten)} "
            f"Agenten haben Ergebnisse geliefert"
        )

        # Schritt 2: Konsistenz- und Gewichtungsprüfung
        gesamtpunktzahl = self._berechne_gesamtpunktzahl(ergebnisse)
        gesamtbewertung = self._punktzahl_zu_bewertung(gesamtpunktzahl)

        # Schritt 3: Priorisierung der Verbesserungsvorschläge
        prioritaeten = self._priorisiere_verbesserungen(ergebnisse)

        # Schritt 4: Zusammenfassung generieren
        zusammenfassung = self._erstelle_zusammenfassung(
            ergebnisse, gesamtpunktzahl, gesamtbewertung
        )

        elapsed = (datetime.now() - start_time).total_seconds()
        logger.info(
            f"[Orchestrator] Bewertung abgeschlossen in {elapsed:.1f}s: "
            f"{gesamtbewertung.value} ({gesamtpunktzahl:.1f})"
        )

        return Feedbackbericht(
            dateiname=dokument.dateiname,
            ergebnisse=ergebnisse,
            gesamtbewertung=gesamtbewertung,
            gesamtpunktzahl=round(gesamtpunktzahl, 1),
            zusammenfassung=zusammenfassung,
            prioritaeten=prioritaeten,
        )

    def _fuehre_agenten_parallel_aus(
        self, dokument: DokumentInput
    ) -> list[AgentErgebnis]:
        """Führt alle Agenten parallel aus mit Retry bei Fehlern."""
        ergebnisse = []

        with ThreadPoolExecutor(max_workers=1) as executor:
            futures = {
                executor.submit(
                    self._agent_mit_retry, agent, dokument
                ): agent
                for agent in self.agenten
            }

            for future in as_completed(futures):
                agent = futures[future]
                try:
                    ergebnis = future.result(
                        timeout=settings.max_processing_time_seconds
                    )
                    ergebnisse.append(ergebnis)
                except Exception as e:
                    logger.error(f"[Orchestrator] {agent.name} Timeout/Fehler: {e}")
                    ergebnisse.append(AgentErgebnis(
                        agent_name=agent.name,
                        kriterium=agent.kriterium,
                        bewertung=Bewertungsstufe.NICHT_BEWERTET,
                        fehler=f"Timeout oder kritischer Fehler: {str(e)}",
                    ))

        # Sortieren nach Agent-Reihenfolge
        reihenfolge = {a.name: i for i, a in enumerate(self.agenten)}
        ergebnisse.sort(key=lambda e: reihenfolge.get(e.agent_name, 99))

        return ergebnisse

    def _agent_mit_retry(
        self, agent: BasisAgent, dokument: DokumentInput
    ) -> AgentErgebnis:
        """Führt einen Agenten aus mit Retry bei Fehlern."""
        import time
        for versuch in range(MAX_RETRIES + 1):
            ergebnis = agent.analysiere(dokument)
            if ergebnis.fehler is None:
                time.sleep(5)  # Pause zwischen Agenten gegen Rate-Limit
                return ergebnis
            # Bei Rate-Limit: länger warten
            if "429" in str(ergebnis.fehler) or "rate_limit" in str(ergebnis.fehler):
                wartezeit = 30 * (versuch + 1)
                logger.warning(
                    f"[Orchestrator] {agent.name} Rate-Limit erreicht. "
                    f"Warte {wartezeit}s..."
                )
                time.sleep(wartezeit)
            elif versuch < MAX_RETRIES:
                logger.warning(
                    f"[Orchestrator] {agent.name} Versuch {versuch + 1} "
                    f"fehlgeschlagen: {ergebnis.fehler}. Retry..."
                )
                time.sleep(5)
        return ergebnis  # Letzter Versuch, auch wenn fehlerhaft

    def _berechne_gesamtpunktzahl(
        self, ergebnisse: list[AgentErgebnis]
    ) -> float:
        """Berechnet die gewichtete Gesamtpunktzahl."""
        gesamt = 0.0
        gewicht_summe = 0.0

        for ergebnis in ergebnisse:
            if ergebnis.punktzahl is not None:
                gewicht = KRITERIEN_GEWICHTUNG.get(ergebnis.agent_name, 0.0)
                gesamt += ergebnis.punktzahl * gewicht
                gewicht_summe += gewicht

        if gewicht_summe > 0:
            # Normalisieren falls nicht alle Agenten bewertet haben
            return gesamt / gewicht_summe
        return 0.0

    def _punktzahl_zu_bewertung(self, punktzahl: float) -> Bewertungsstufe:
        """Wandelt Punktzahl in Bewertungsstufe um."""
        if punktzahl >= 85:
            return Bewertungsstufe.SEHR_GUT
        elif punktzahl >= 70:
            return Bewertungsstufe.GUT
        elif punktzahl >= 50:
            return Bewertungsstufe.GENUEGEND
        else:
            return Bewertungsstufe.UNGENUEGEND

    def _priorisiere_verbesserungen(
        self, ergebnisse: list[AgentErgebnis]
    ) -> list[str]:
        """
        Erstellt eine priorisierte Liste der wichtigsten Verbesserungen.
        Sortiert nach Gewichtung des Kriteriums und Schwere der Mängel.
        """
        prio_items = []
        for ergebnis in ergebnisse:
            gewicht = KRITERIEN_GEWICHTUNG.get(ergebnis.agent_name, 0.0)
            schwere = 0
            if ergebnis.punktzahl is not None:
                schwere = max(0, 100 - ergebnis.punktzahl)
            
            for vorschlag in ergebnis.verbesserungsvorschlaege:
                prio_items.append({
                    "text": f"[{ergebnis.kriterium}] {vorschlag}",
                    "score": schwere * gewicht,
                })

        # Sortieren nach Priorität (höchster Score zuerst)
        prio_items.sort(key=lambda x: x["score"], reverse=True)
        return [item["text"] for item in prio_items[:10]]  # Top 10

    def _erstelle_zusammenfassung(
        self,
        ergebnisse: list[AgentErgebnis],
        gesamtpunktzahl: float,
        gesamtbewertung: Bewertungsstufe,
    ) -> str:
        """Erstellt eine textuelle Zusammenfassung der Bewertung."""
        bewertung_label = {
            Bewertungsstufe.SEHR_GUT: "sehr gut",
            Bewertungsstufe.GUT: "gut",
            Bewertungsstufe.GENUEGEND: "genügend",
            Bewertungsstufe.UNGENUEGEND: "ungenügend",
        }

        zeilen = [
            f"Gesamtbewertung: {bewertung_label.get(gesamtbewertung, 'nicht bewertet')} "
            f"({gesamtpunktzahl:.1f}/100)\n",
            "Ergebnisse pro Kriterium:",
        ]

        for ergebnis in ergebnisse:
            if ergebnis.fehler:
                zeilen.append(f"  • {ergebnis.kriterium}: FEHLER ({ergebnis.fehler})")
            elif ergebnis.punktzahl is not None:
                label = bewertung_label.get(ergebnis.bewertung, "?")
                zeilen.append(
                    f"  • {ergebnis.kriterium}: {label} ({ergebnis.punktzahl:.0f}/100)"
                )

        # Stärken
        alle_staerken = []
        for e in ergebnisse:
            alle_staerken.extend(e.staerken[:2])  # Max 2 pro Kriterium
        if alle_staerken:
            zeilen.append("\nStärken:")
            for s in alle_staerken[:6]:
                zeilen.append(f"  + {s}")

        # Schwächen
        alle_schwaechen = []
        for e in ergebnisse:
            alle_schwaechen.extend(e.schwaechen[:2])
        if alle_schwaechen:
            zeilen.append("\nSchwächen:")
            for s in alle_schwaechen[:6]:
                zeilen.append(f"  - {s}")

        return "\n".join(zeilen)

    def exportiere_json(
        self, bericht: Feedbackbericht, pfad: Optional[Path] = None
    ) -> Path:
        """Exportiert den Feedbackbericht als JSON-Datei."""
        if pfad is None:
            pfad = (
                settings.output_dir
                / f"feedback_{bericht.dateiname}_{bericht.datum.strftime('%Y%m%d_%H%M%S')}.json"
            )
        pfad.parent.mkdir(parents=True, exist_ok=True)
        pfad.write_text(
            bericht.model_dump_json(indent=2), encoding="utf-8"
        )
        logger.info(f"[Orchestrator] JSON-Bericht exportiert: {pfad}")
        return pfad

    def exportiere_html(
        self, bericht: Feedbackbericht, pfad: Optional[Path] = None
    ) -> Path:
        """Exportiert den Feedbackbericht als HTML mit farblicher Heatmap."""
        from orchestrator.bericht import speichere_html_bericht
        if pfad is None:
            pfad = (
                settings.output_dir
                / f"feedback_{bericht.dateiname}_{bericht.datum.strftime('%Y%m%d_%H%M%S')}.html"
            )
        return speichere_html_bericht(bericht, pfad)
