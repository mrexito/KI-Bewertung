"""
Datenmodelle für das KI-Bewertungssystem.
Definiert die Strukturen für Input, Output und Feedbackberichte.
"""

from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum
from datetime import datetime


class Bewertungsstufe(str, Enum):
    """Bewertungsskala für jedes Kriterium."""
    SEHR_GUT = "sehr_gut"
    GUT = "gut"
    GENUEGEND = "genuegend"
    UNGENUEGEND = "ungenuegend"
    NICHT_BEWERTET = "nicht_bewertet"


class TextSegment(BaseModel):
    """Ein logischer Abschnitt der Studienarbeit."""
    titel: str = Field(description="Titel des Abschnitts")
    inhalt: str = Field(description="Textinhalt des Abschnitts")
    seite_von: Optional[int] = None
    seite_bis: Optional[int] = None


class DokumentInput(BaseModel):
    """Eingabedaten nach Preprocessing."""
    dateiname: str
    format: str  # "pdf" oder "docx"
    volltext: str
    segmente: list[TextSegment] = []
    seitenzahl: int = 0
    metadaten: dict = {}


class AgentErgebnis(BaseModel):
    """Standardisiertes Ergebnis eines einzelnen Agenten."""
    agent_name: str
    kriterium: str
    bewertung: Bewertungsstufe = Bewertungsstufe.NICHT_BEWERTET
    punktzahl: Optional[float] = Field(default=None, ge=0, le=100)
    staerken: list[str] = []
    schwaechen: list[str] = []
    verbesserungsvorschlaege: list[str] = []
    details: str = ""
    fehler: Optional[str] = None


class Feedbackbericht(BaseModel):
    """Konsolidierter Feedbackbericht des Orchestrator-Agenten."""
    dateiname: str
    datum: datetime = Field(default_factory=datetime.now)
    ergebnisse: list[AgentErgebnis] = []
    gesamtbewertung: Optional[Bewertungsstufe] = None
    gesamtpunktzahl: Optional[float] = Field(default=None, ge=0, le=100)
    zusammenfassung: str = ""
    prioritaeten: list[str] = Field(
        default=[], description="Priorisierte Verbesserungsvorschläge"
    )
