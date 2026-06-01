"""
Basis-Klasse für alle Bewertungsagenten.
Definiert die gemeinsame Schnittstelle und LangChain-Integration.
"""

import logging
import json
import re
from abc import ABC, abstractmethod
from typing import Optional

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.models import DokumentInput, AgentErgebnis, Bewertungsstufe
from config.settings import settings

logger = logging.getLogger(__name__)


class BasisAgent(ABC):
    """
    Abstrakte Basis-Klasse für Bewertungsagenten.
    Jeder Agent analysiert einen spezifischen Aspekt der Studienarbeit.
    """

    def __init__(self, llm=None):
        """
        Args:
            llm: LangChain LLM-Instanz. Falls None, wird aus Settings erstellt.
        """
        self.llm = llm or self._erstelle_llm()

    @property
    @abstractmethod
    def name(self) -> str:
        """Eindeutiger Name des Agenten."""
        ...

    @property
    @abstractmethod
    def kriterium(self) -> str:
        """Bewertungskriterium, das dieser Agent prüft."""
        ...

    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """System-Prompt für den LLM-Aufruf."""
        ...

    @abstractmethod
    def _erstelle_user_prompt(self, dokument: DokumentInput) -> str:
        """Erstellt den User-Prompt mit dem zu analysierenden Text."""
        ...

    def analysiere(self, dokument: DokumentInput) -> AgentErgebnis:
        """
        Hauptmethode: Führt die Analyse durch und gibt ein AgentErgebnis zurück.
        """
        logger.info(f"[{self.name}] Starte Analyse: {dokument.dateiname}")

        try:
            # Prompt erstellen
            prompt = ChatPromptTemplate.from_messages([
                ("system", self.system_prompt),
                ("user", "{user_input}")
            ])

            # Chain zusammenbauen
            chain = prompt | self.llm | StrOutputParser()

            # Ausführen
            user_input = self._erstelle_user_prompt(dokument)
            antwort = chain.invoke({"user_input": user_input})

            # Ergebnis parsen
            ergebnis = self._parse_ergebnis(antwort)
            logger.info(
                f"[{self.name}] Analyse abgeschlossen: "
                f"{ergebnis.bewertung.value} ({ergebnis.punktzahl})"
            )
            return ergebnis

        except Exception as e:
            logger.error(f"[{self.name}] Fehler bei Analyse: {e}")
            return AgentErgebnis(
                agent_name=self.name,
                kriterium=self.kriterium,
                bewertung=Bewertungsstufe.NICHT_BEWERTET,
                fehler=str(e),
            )

    def _parse_ergebnis(self, antwort: str) -> AgentErgebnis:
        """
        Parst die LLM-Antwort in ein strukturiertes AgentErgebnis.
        Erwartet JSON im Antwortformat. Robust gegen Markdown-Codeblöcke,
        zusätzlichen Text, und fehlerhafte Formatierung.
        """
        try:
            # Schritt 1: Markdown-Codeblock entfernen (```json ... ```)
            cleaned = antwort.strip()
            cleaned = re.sub(r"^```(?:json)?\s*\n?", "", cleaned)
            cleaned = re.sub(r"\n?```\s*$", "", cleaned)
            cleaned = cleaned.strip()

            # Schritt 2: JSON-Objekt extrahieren (äusserstes { ... })
            brace_depth = 0
            start = None
            end = None
            for i, ch in enumerate(cleaned):
                if ch == "{":
                    if brace_depth == 0:
                        start = i
                    brace_depth += 1
                elif ch == "}":
                    brace_depth -= 1
                    if brace_depth == 0 and start is not None:
                        end = i + 1
                        break

            if start is not None and end is not None:
                json_str = cleaned[start:end]
            else:
                raise ValueError("Kein vollständiges JSON-Objekt gefunden")

            data = json.loads(json_str)

            # Schritt 3: Bewertungsstufe mappen (flexibel)
            bewertung_map = {
                "sehr_gut": Bewertungsstufe.SEHR_GUT,
                "sehr gut": Bewertungsstufe.SEHR_GUT,
                "gut": Bewertungsstufe.GUT,
                "genuegend": Bewertungsstufe.GENUEGEND,
                "genügend": Bewertungsstufe.GENUEGEND,
                "ungenuegend": Bewertungsstufe.UNGENUEGEND,
                "ungenügend": Bewertungsstufe.UNGENUEGEND,
            }
            bewertung_str = str(data.get("bewertung", "nicht_bewertet")).lower().strip()
            bewertung = bewertung_map.get(
                bewertung_str, Bewertungsstufe.NICHT_BEWERTET
            )

            # Schritt 4: Punktzahl validieren
            punktzahl = data.get("punktzahl")
            if punktzahl is not None:
                punktzahl = max(0, min(100, float(punktzahl)))

            # Schritt 5: Listen sicherstellen
            def ensure_list(val):
                if isinstance(val, list):
                    return [str(v) for v in val]
                if isinstance(val, str):
                    return [val] if val else []
                return []

            return AgentErgebnis(
                agent_name=self.name,
                kriterium=self.kriterium,
                bewertung=bewertung,
                punktzahl=punktzahl,
                staerken=ensure_list(data.get("staerken", [])),
                schwaechen=ensure_list(data.get("schwaechen", [])),
                verbesserungsvorschlaege=ensure_list(data.get("verbesserungsvorschlaege", [])),
                details=str(data.get("details", "")),
            )
        except (json.JSONDecodeError, ValueError, TypeError, KeyError) as e:
            logger.warning(
                f"[{self.name}] JSON-Parsing fehlgeschlagen: {e}. "
                f"Verwende Freitext-Antwort."
            )
            return AgentErgebnis(
                agent_name=self.name,
                kriterium=self.kriterium,
                details=antwort[:2000],  # Länge begrenzen
            )

    def _erstelle_llm(self):
        """Erstellt die LLM-Instanz basierend auf den Settings."""
        if settings.llm.provider == "openai":
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(
                model=settings.llm.model,
                temperature=settings.llm.temperature,
                max_tokens=settings.llm.max_tokens,
                api_key=settings.llm.api_key or None,
            )
        elif settings.llm.provider == "anthropic":
            from langchain_anthropic import ChatAnthropic
            return ChatAnthropic(
                model_name=settings.llm.model,
                temperature=settings.llm.temperature,
                max_tokens=settings.llm.max_tokens,
                anthropic_api_key=settings.llm.api_key or None,
            )
        else:
            raise ValueError(f"Unbekannter LLM-Provider: {settings.llm.provider}")

    def _truncate_text(self, text: str, max_chars: int = 4000) -> str:
        """Kürzt Text auf maximale Zeichenanzahl für den LLM-Kontext."""
        if len(text) <= max_chars:
            return text
        half = max_chars // 2
        return (
            text[:half]
            + f"\n\n[... {len(text) - max_chars} Zeichen gekürzt ...]\n\n"
            + text[-half:]
        )


# Standard JSON-Antwortformat, das alle Agenten nutzen
ANTWORT_FORMAT_INSTRUKTION = """
Antworte ausschliesslich im folgenden JSON-Format (kein zusätzlicher Text):
{{
    "bewertung": "sehr_gut" | "gut" | "genuegend" | "ungenuegend",
    "punktzahl": <0-100>,
    "staerken": ["Stärke 1", "Stärke 2", ...],
    "schwaechen": ["Schwäche 1", "Schwäche 2", ...],
    "verbesserungsvorschlaege": ["Vorschlag 1", "Vorschlag 2", ...],
    "details": "Detaillierte Erläuterung der Bewertung"
}}

Bewertungsskala:
- sehr_gut (85-100): Exzellente Qualität, kaum Mängel
- gut (70-84): Gute Qualität, kleinere Mängel
- genuegend (50-69): Akzeptable Qualität, deutliche Mängel
- ungenuegend (0-49): Unzureichende Qualität, schwerwiegende Mängel
"""
