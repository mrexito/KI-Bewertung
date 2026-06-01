"""
Zentrale Konfiguration für das KI-Bewertungssystem.
Lädt Einstellungen aus .env und definiert Systemkonstanten.
"""

import os
from pathlib import Path
from pydantic import BaseModel, Field
from typing import Optional

# Projektverzeichnis
BASE_DIR = Path(__file__).resolve().parent.parent


class LLMSettings(BaseModel):
    """Konfiguration für den LLM-Provider."""
    provider: str = Field(default="openai", description="LLM Provider: 'openai' oder 'anthropic'")
    api_key: str = Field(default="", description="API-Key für den LLM-Provider")
    model: str = Field(default="gpt-4o", description="Modellname")
    temperature: float = Field(default=0.2, description="Temperatur für konsistente Bewertungen")
    max_tokens: int = Field(default=4096, description="Maximale Antwortlänge")


class AgentConfig(BaseModel):
    """Konfiguration für einen einzelnen Agenten."""
    name: str
    description: str
    kriterium: str
    enabled: bool = True


class SystemSettings(BaseModel):
    """Gesamte Systemkonfiguration."""
    
    llm: LLMSettings = LLMSettings()
    output_dir: Path = Field(default=BASE_DIR / "output")
    log_level: str = Field(default="INFO")
    
    # Performance-Anforderung: < 2 Minuten für 10-30 Seiten
    max_processing_time_seconds: int = 120
    
    # Unterstützte Dateiformate
    supported_formats: list[str] = [".pdf", ".docx"]
    
    # Agenten-Definitionen gemäss Feedback Herr Gimeno (7 Agenten)
    agents: list[AgentConfig] = [
        AgentConfig(
            name="agent_a_grammatik",
            description="Grammatik-Agent: Rechtschreibung, Zeichensetzung, Grammatik, Fachterminologie",
            kriterium="Kriterium 1: Sprache und Grammatik"
        ),
        AgentConfig(
            name="agent_b_stil",
            description="Stil-Agent: Kohärenz, Konsistenz, Lesbarkeit, Übergänge",
            kriterium="Kriterium 2: Stil, Kohärenz und Lesbarkeit"
        ),
        AgentConfig(
            name="agent_c_struktur",
            description="Struktur-Agent: Gliederung, Forschungsfrage, Kapitelabfolge",
            kriterium="Kriterium 3: Struktur und Aufbau"
        ),
        AgentConfig(
            name="agent_d_inhalt",
            description="Inhalts-Agent: Argumentationstiefe, Originalität, theoretische Konzepte",
            kriterium="Kriterium 4: Inhaltliche Qualität und Argumentation"
        ),
        AgentConfig(
            name="agent_e_zitation",
            description="Zitations-Agent: APA-Prüfung, bidirektionaler Abgleich, DOI-Validierung",
            kriterium="Kriterium 5: Quellen, Zitation und akademische Integrität"
        ),
        AgentConfig(
            name="agent_f_layout",
            description="Layout-Agent: Tabellen, Abbildungen, Nummerierung, Captions, Verzeichnisse",
            kriterium="Kriterium 6: Layout und formelle Aspekte"
        ),
        AgentConfig(
            name="agent_g_orchestrator",
            description="Orchestrator-Agent: Triggerung, Sammlung, Konsolidierung, Feedbackbericht",
            kriterium="Gesamtbewertung und Konsolidierung"
        ),
    ]


def load_settings() -> SystemSettings:
    """Lädt die Konfiguration aus Umgebungsvariablen."""
    
    # .env laden falls vorhanden
    env_path = BASE_DIR / ".env"
    if env_path.exists():
        from dotenv import load_dotenv
        load_dotenv(env_path)
    
    llm_settings = LLMSettings(
        provider=os.getenv("LLM_PROVIDER", "openai"),
        api_key=os.getenv("OPENAI_API_KEY", ""),
        model=os.getenv("OPENAI_MODEL", "gpt-4o"),
    )
    
    return SystemSettings(
        llm=llm_settings,
        output_dir=Path(os.getenv("OUTPUT_DIR", str(BASE_DIR / "output"))),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
    )


# Singleton
settings = load_settings()
