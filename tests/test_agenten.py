"""
Test: Alle Agenten und Orchestrator (ohne LLM-Aufruf).
Prüft Imports, Instanziierung, Prompt-Generierung und Orchestrator-Logik.
"""

import sys
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.models import (
    DokumentInput, TextSegment, AgentErgebnis,
    Feedbackbericht, Bewertungsstufe
)
from preprocessing.pipeline import PreprocessingPipeline


def erstelle_test_dokument() -> DokumentInput:
    """Erstellt ein Testdokument für die Agent-Tests."""
    return DokumentInput(
        dateiname="test_studienarbeit.pdf",
        format="pdf",
        volltext=(
            "1. Einleitung\n"
            "Die vorliegende Arbeit untersucht den Einsatz von KI-Agenten "
            "zur automatisierten Bewertung von Studienarbeiten. Die Forschungsfrage "
            "lautet: Wie können KI-Systeme die Bewertungsqualität verbessern?\n\n"
            "2. Theoretischer Rahmen\n"
            "Laut Brookhart (2018) sind klare Bewertungskriterien essentiell.\n\n"
            "3. Methodik\n"
            "Es wird ein iteratives Vorgehen gewählt (Li & Ng, 2024).\n\n"
            "4. Ergebnisse\n"
            "Die Tabelle 1 zeigt die Ergebnisse. Abbildung 1 visualisiert den Prozess.\n\n"
            "5. Fazit\n"
            "KI-Agenten können die Bewertung unterstützen.\n\n"
            "Literaturverzeichnis\n"
            "Brookhart, S. M. (2018). Appropriate criteria. Frontiers in Education, 3, 22.\n"
            "Li, S., & Ng, V. (2024). Automated essay scoring. IJCAI.\n"
        ),
        segmente=[
            TextSegment(titel="Einleitung", inhalt="Die vorliegende Arbeit..."),
            TextSegment(titel="Theoretischer Rahmen", inhalt="Laut Brookhart..."),
            TextSegment(titel="Methodik", inhalt="Es wird ein iteratives..."),
            TextSegment(titel="Ergebnisse", inhalt="Die Tabelle 1 zeigt..."),
            TextSegment(titel="Fazit", inhalt="KI-Agenten können..."),
            TextSegment(titel="Literaturverzeichnis", inhalt="Brookhart, S. M..."),
        ],
        seitenzahl=12,
        metadaten={
            "hat_literaturverzeichnis": True,
            "abbildungen_referenziert": 1,
            "tabellen_referenziert": 1,
            "literaturverzeichnis_text": (
                "Brookhart, S. M. (2018). Appropriate criteria. "
                "Frontiers in Education, 3, 22.\n"
                "Li, S., & Ng, V. (2024). Automated essay scoring. IJCAI.\n"
            ),
            "abbildungen_tabellen": {
                "abbildungen": [{"nummer": "1", "referenziert": True}],
                "tabellen": [{"nummer": "1", "referenziert": True}],
            },
        },
    )


def test_agent_imports():
    """Teste ob alle Agenten importiert werden können."""
    print("=" * 60)
    print("TEST 1: Agent-Imports")
    print("=" * 60)

    try:
        from agents import (
            BasisAgent, GrammatikAgent, StilAgent, StrukturAgent,
            InhaltsAgent, ZitationsAgent, LayoutAgent, ALLE_AGENTEN
        )
        print(f"  ✅ Alle 6 Agenten-Klassen importiert")
        print(f"     ALLE_AGENTEN enthält {len(ALLE_AGENTEN)} Klassen")

        # Prüfe ob alle von BasisAgent erben
        for klass in ALLE_AGENTEN:
            assert issubclass(klass, BasisAgent), f"{klass.__name__} erbt nicht von BasisAgent"
        print(f"  ✅ Alle Agenten erben von BasisAgent")

        return True
    except Exception as e:
        print(f"  ❌ Fehler: {e}")
        return False


def test_agent_instanziierung():
    """Teste ob alle Agenten instanziiert werden können (ohne LLM)."""
    print("\n" + "=" * 60)
    print("TEST 2: Agent-Instanziierung (ohne LLM)")
    print("=" * 60)

    from agents import ALLE_AGENTEN

    # Dummy-LLM (gibt immer leeren String zurück)
    class DummyLLM:
        def invoke(self, *args, **kwargs):
            return '{"bewertung": "gut", "punktzahl": 75, "staerken": [], "schwaechen": [], "verbesserungsvorschlaege": [], "details": "Test"}'
        def bind(self, *args, **kwargs):
            return self

    alle_ok = True
    for AgentKlasse in ALLE_AGENTEN:
        try:
            agent = AgentKlasse(llm=DummyLLM())
            print(f"  ✅ {agent.name}")
            print(f"     Kriterium: {agent.kriterium}")
            print(f"     System-Prompt: {len(agent.system_prompt)} Zeichen")
        except Exception as e:
            print(f"  ❌ {AgentKlasse.__name__}: {e}")
            alle_ok = False

    return alle_ok


def test_prompt_generierung():
    """Teste ob User-Prompts korrekt generiert werden."""
    print("\n" + "=" * 60)
    print("TEST 3: Prompt-Generierung")
    print("=" * 60)

    from agents import ALLE_AGENTEN

    class DummyLLM:
        def invoke(self, *args, **kwargs):
            return ""

    dokument = erstelle_test_dokument()
    alle_ok = True

    for AgentKlasse in ALLE_AGENTEN:
        try:
            agent = AgentKlasse(llm=DummyLLM())
            prompt = agent._erstelle_user_prompt(dokument)
            assert len(prompt) > 50, "Prompt zu kurz"
            assert dokument.dateiname in prompt, "Dateiname fehlt im Prompt"
            print(f"  ✅ {agent.name}: {len(prompt)} Zeichen")
        except Exception as e:
            print(f"  ❌ {AgentKlasse.__name__}: {e}")
            alle_ok = False

    return alle_ok


def test_zitations_extraktion():
    """Teste die Zitations-Extraktion des Zitations-Agenten."""
    print("\n" + "=" * 60)
    print("TEST 4: In-Text-Zitationen Extraktion")
    print("=" * 60)

    from agents.agent_e_zitation import ZitationsAgent

    class DummyLLM:
        def invoke(self, *args, **kwargs):
            return ""

    agent = ZitationsAgent(llm=DummyLLM())
    
    test_text = (
        "Laut Brookhart (2018) sind Kriterien wichtig. "
        "Dies bestätigen auch Li & Ng (2024). "
        "Weitere Studien (Misgna et al., 2025) zeigen ähnliche Resultate. "
        "Der Ansatz von Alshakhi (2025) ist ebenfalls relevant."
    )

    zitationen = agent._extrahiere_intext_zitationen(test_text)
    print(f"  Gefundene Zitationen: {len(zitationen)}")
    for z in zitationen:
        print(f"    - {z}")

    # Mindestens die offensichtlichen Zitationen sollten gefunden werden
    assert len(zitationen) >= 3, f"Nur {len(zitationen)} Zitationen gefunden (erwartet ≥3)"
    print(f"  ✅ Zitationsextraktion funktioniert")
    return True


def test_orchestrator_logik():
    """Teste die Orchestrator-Logik ohne LLM-Aufrufe."""
    print("\n" + "=" * 60)
    print("TEST 5: Orchestrator-Logik (Konsolidierung)")
    print("=" * 60)

    from orchestrator.orchestrator import OrchestratorAgent, KRITERIEN_GEWICHTUNG

    # Simulierte Agent-Ergebnisse
    ergebnisse = [
        AgentErgebnis(
            agent_name="agent_a_grammatik",
            kriterium="Kriterium 1: Sprache und Grammatik",
            bewertung=Bewertungsstufe.GUT,
            punktzahl=78,
            staerken=["Korrekte Fachterminologie", "Wenige Tippfehler"],
            schwaechen=["Vereinzelte Kommafehler"],
            verbesserungsvorschlaege=["Kommasetzung bei Nebensätzen prüfen"],
        ),
        AgentErgebnis(
            agent_name="agent_b_stil",
            kriterium="Kriterium 2: Stil, Kohärenz und Lesbarkeit",
            bewertung=Bewertungsstufe.SEHR_GUT,
            punktzahl=88,
            staerken=["Klarer Gedankengang"],
            schwaechen=[],
            verbesserungsvorschlaege=[],
        ),
        AgentErgebnis(
            agent_name="agent_c_struktur",
            kriterium="Kriterium 3: Struktur und Aufbau",
            bewertung=Bewertungsstufe.GUT,
            punktzahl=72,
            staerken=["Alle Hauptkapitel vorhanden"],
            schwaechen=["Forschungsfrage unklar formuliert"],
            verbesserungsvorschlaege=["Forschungsfrage schärfer formulieren"],
        ),
        AgentErgebnis(
            agent_name="agent_d_inhalt",
            kriterium="Kriterium 4: Inhaltliche Qualität und Argumentation",
            bewertung=Bewertungsstufe.GENUEGEND,
            punktzahl=62,
            staerken=["Relevantes Thema"],
            schwaechen=["Oberflächliche Analyse", "Fehlende kritische Reflexion"],
            verbesserungsvorschlaege=["Analyse vertiefen", "Gegenargumente einbeziehen"],
        ),
        AgentErgebnis(
            agent_name="agent_e_zitation",
            kriterium="Kriterium 5: Quellen, Zitation und akademische Integrität",
            bewertung=Bewertungsstufe.GUT,
            punktzahl=75,
            staerken=["APA-Format korrekt"],
            schwaechen=["2 fehlende Quellenverweise"],
            verbesserungsvorschlaege=["Fehlende Quellenverweise ergänzen"],
        ),
        AgentErgebnis(
            agent_name="agent_f_layout",
            kriterium="Kriterium 6: Layout und formelle Aspekte",
            bewertung=Bewertungsstufe.GUT,
            punktzahl=80,
            staerken=["Konsistentes Layout"],
            schwaechen=["Tabelle 3 ohne Textverweis"],
            verbesserungsvorschlaege=["Alle Tabellen im Text referenzieren"],
        ),
    ]

    # Orchestrator-Methoden testen
    class DummyLLM:
        def invoke(self, *args, **kwargs):
            return ""

    orch = OrchestratorAgent(llm=DummyLLM())

    # Gesamtpunktzahl
    gesamt = orch._berechne_gesamtpunktzahl(ergebnisse)
    print(f"  Gesamtpunktzahl: {gesamt:.1f}/100")
    # Gewichtete Berechnung: 78*0.15 + 88*0.15 + 72*0.15 + 62*0.25 + 75*0.15 + 80*0.15
    erwartet = 78*0.15 + 88*0.15 + 72*0.15 + 62*0.25 + 75*0.15 + 80*0.15
    assert abs(gesamt - erwartet) < 0.1, f"Erwartet {erwartet:.1f}, erhalten {gesamt:.1f}"
    print(f"  ✅ Gewichtete Berechnung korrekt (erwartet: {erwartet:.1f})")

    # Bewertung
    bewertung = orch._punktzahl_zu_bewertung(gesamt)
    print(f"  Gesamtbewertung: {bewertung.value}")

    # Priorisierung
    prios = orch._priorisiere_verbesserungen(ergebnisse)
    print(f"  Priorisierte Verbesserungen ({len(prios)}):")
    for i, p in enumerate(prios[:5]):
        print(f"    {i+1}. {p}")

    # Zusammenfassung
    zusammenfassung = orch._erstelle_zusammenfassung(ergebnisse, gesamt, bewertung)
    print(f"\n  Zusammenfassung ({len(zusammenfassung)} Zeichen):")
    for zeile in zusammenfassung.split("\n")[:10]:
        print(f"    {zeile}")

    # Feedbackbericht
    bericht = Feedbackbericht(
        dateiname="test.pdf",
        ergebnisse=ergebnisse,
        gesamtbewertung=bewertung,
        gesamtpunktzahl=round(gesamt, 1),
        zusammenfassung=zusammenfassung,
        prioritaeten=prios,
    )
    json_str = bericht.model_dump_json(indent=2)
    print(f"\n  ✅ Feedbackbericht erstellt: {len(json_str)} Zeichen JSON")

    # Exportieren
    output_path = Path(__file__).resolve().parent.parent / "output" / "test_bericht.json"
    output_path.write_text(json_str, encoding="utf-8")
    print(f"  ✅ Exportiert: {output_path}")

    return True


def test_preprocessing_mit_realer_datei():
    """Teste End-to-End: Preprocessing → Dokument für Agenten."""
    print("\n" + "=" * 60)
    print("TEST 6: End-to-End Preprocessing → Agent-Input")
    print("=" * 60)

    projekt_dir = Path(__file__).resolve().parent.parent
    test_datei = None
    # Suche nach einer PDF im examples/ Ordner oder Projektverzeichnis
    for suchpfad in [projekt_dir / "examples", projekt_dir]:
        pdfs = list(suchpfad.glob("*.pdf"))
        if pdfs:
            test_datei = pdfs[0]
            break
    if test_datei is None:
        print(f"  ⚠️  Testdatei nicht vorhanden")
        return True

    pipeline = PreprocessingPipeline(test_datei)
    dokument = pipeline.verarbeite()

    from agents import ALLE_AGENTEN

    class DummyLLM:
        def invoke(self, *args, **kwargs):
            return ""

    print(f"  Dokument: {dokument.dateiname} ({dokument.seitenzahl} Seiten)")
    
    for AgentKlasse in ALLE_AGENTEN:
        agent = AgentKlasse(llm=DummyLLM())
        prompt = agent._erstelle_user_prompt(dokument)
        print(f"  ✅ {agent.name}: Prompt generiert ({len(prompt)} Zeichen)")

    print(f"\n  ✅ End-to-End Datenfluss funktioniert")
    return True


def main():
    print("🔧 Phase 3 – Agenten & Orchestrator Verifikation")
    print("   Automatisierte Bewertung von Studienarbeiten durch KI-Agenten")
    print()

    ergebnisse = {
        "Agent-Imports": test_agent_imports(),
        "Agent-Instanziierung": test_agent_instanziierung(),
        "Prompt-Generierung": test_prompt_generierung(),
        "Zitations-Extraktion": test_zitations_extraktion(),
        "Orchestrator-Logik": test_orchestrator_logik(),
        "End-to-End Datenfluss": test_preprocessing_mit_realer_datei(),
    }

    print("\n" + "=" * 60)
    print("ZUSAMMENFASSUNG")
    print("=" * 60)

    alle_bestanden = True
    for name, status in ergebnisse.items():
        symbol = "✅" if status else "❌"
        print(f"  {symbol} {name}")
        if not status:
            alle_bestanden = False

    print()
    if alle_bestanden:
        print("🎉 Alle Tests bestanden! Agenten und Orchestrator sind bereit.")
        print("   Nächster Schritt: API-Key konfigurieren und End-to-End testen.")
    else:
        print("⚠️  Einige Tests fehlgeschlagen.")

    return 0 if alle_bestanden else 1


if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.WARNING)
    sys.exit(main())
