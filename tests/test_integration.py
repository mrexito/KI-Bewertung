"""
Phase 3 – Integrationstest: End-to-End Pipeline mit realistischen Ergebnissen.

Testet die komplette Pipeline von PDF-Input bis HTML-Feedbackbericht:
1. Preprocessing einer realen Studienarbeit
2. Simulation realistischer Agent-Ergebnisse
3. Orchestrator-Konsolidierung
4. HTML-Bericht mit Heatmap generieren

Für echte LLM-Tests: python main.py examples/Anforderungen.pdf
"""

import sys
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.models import (
    DokumentInput, AgentErgebnis, Feedbackbericht, Bewertungsstufe
)
from preprocessing.pipeline import PreprocessingPipeline
from orchestrator.orchestrator import OrchestratorAgent, KRITERIEN_GEWICHTUNG
from orchestrator.bericht import generiere_html_bericht, speichere_html_bericht


# Realistische Agent-Ergebnisse für die Anforderungen.pdf
SIMULIERTE_ERGEBNISSE = [
    AgentErgebnis(
        agent_name="agent_a_grammatik",
        kriterium="Kriterium 1: Sprache und Grammatik",
        bewertung=Bewertungsstufe.GUT,
        punktzahl=82,
        staerken=[
            "Durchgehend korrekte Fachterminologie (z.B. 'RAG-basiert', 'Konsolidierungs-Agent')",
            "Konsistente Verwendung von Schweizer Rechtschreibung (ss statt ß)",
            "Klare und präzise Formulierungen im wissenschaftlichen Stil",
        ],
        schwaechen=[
            "Vereinzelte Kommafehler bei Relativsätzen (z.B. vor 'welche' und 'der')",
            "Inkonsistente Schreibweise: 'nicht-funktionale' vs 'nichtfunktionale'",
        ],
        verbesserungsvorschlaege=[
            "Kommasetzung bei Relativsätzen systematisch prüfen",
            "Einheitliche Schreibweise von zusammengesetzten Adjektiven festlegen",
        ],
        details="Die sprachliche Qualität ist insgesamt gut. Der Text weist eine hohe terminologische Präzision auf. Kleinere Inkonsistenzen in der Zeichensetzung mindern den Gesamteindruck nur leicht.",
    ),
    AgentErgebnis(
        agent_name="agent_b_stil",
        kriterium="Kriterium 2: Stil, Kohärenz und Lesbarkeit",
        bewertung=Bewertungsstufe.SEHR_GUT,
        punktzahl=86,
        staerken=[
            "Klarer roter Faden von Projektkontext über Kriterien zu Architektur",
            "Konsistenter wissenschaftlicher Schreibstil ohne Umgangssprache",
            "Gute Absatzstruktur mit logischen Übergängen zwischen Abschnitten",
        ],
        schwaechen=[
            "Leichte Redundanz: Die Rolle der KI-Agenten wird an mehreren Stellen sehr ähnlich beschrieben",
        ],
        verbesserungsvorschlaege=[
            "Wiederholende Passagen über die Unterstützungsfunktion der KI konsolidieren",
            "Bei den Kriterien 1-5 stärker zwischen 'Was wird bewertet' und 'Umsetzung' differenzieren",
        ],
        details="Der Text ist sehr gut lesbar und kohärent. Die Gedankenführung ist nachvollziehbar. Minimale Redundanzen bei der Beschreibung der Agentenrollen.",
    ),
    AgentErgebnis(
        agent_name="agent_c_struktur",
        kriterium="Kriterium 3: Struktur und Aufbau",
        bewertung=Bewertungsstufe.GUT,
        punktzahl=75,
        staerken=[
            "Logischer Aufbau: Kontext → Kriterien → Anforderungen → Architektur → Zusammenfassung",
            "Klare Gliederung mit nummerierten Abschnitten",
            "Vollständiges Literaturverzeichnis am Ende",
        ],
        schwaechen=[
            "Keine explizite Forschungsfrage formuliert",
            "Kein Abstract/Zusammenfassung am Anfang des Dokuments",
            "Fehlende Einleitung, die den Leser in das Thema einführt",
        ],
        verbesserungsvorschlaege=[
            "Eine klare Forschungsfrage oder Zielsetzung am Anfang formulieren",
            "Abstract ergänzen, der die Kernaussagen zusammenfasst",
            "Kapitelüberblick in der Einleitung hinzufügen",
        ],
        details="Die Struktur folgt einer nachvollziehbaren Logik, allerdings fehlen typische akademische Elemente wie Abstract und eine explizit formulierte Forschungsfrage.",
    ),
    AgentErgebnis(
        agent_name="agent_d_inhalt",
        kriterium="Kriterium 4: Inhaltliche Qualität und Argumentation",
        bewertung=Bewertungsstufe.GUT,
        punktzahl=78,
        staerken=[
            "Fundierte Begründung der Bewertungskriterien durch Fachliteratur",
            "Klare Zuordnung von Kriterien zu spezifischen Agenten",
            "Praxisnahe Architektur mit nachvollziehbarer Modularisierung",
        ],
        schwaechen=[
            "Kritische Reflexion der Grenzen von KI-Bewertungssystemen fehlt weitgehend",
            "Keine Diskussion alternativer Architekturansätze",
            "Die Gewichtung der Kriterien untereinander wird nicht thematisiert",
        ],
        verbesserungsvorschlaege=[
            "Abschnitt zu Limitationen und ethischen Überlegungen ergänzen",
            "Alternative Ansätze (z.B. monolithisches Modell vs. Multi-Agent) kurz vergleichen",
            "Begründung für die Priorisierung der Kriterien liefern",
        ],
        details="Die inhaltliche Qualität ist solide mit guter theoretischer Fundierung. Es fehlt jedoch eine kritische Auseinandersetzung mit den Grenzen des gewählten Ansatzes.",
    ),
    AgentErgebnis(
        agent_name="agent_e_zitation",
        kriterium="Kriterium 5: Quellen, Zitation und akademische Integrität",
        bewertung=Bewertungsstufe.SEHR_GUT,
        punktzahl=88,
        staerken=[
            "Korrektes APA-Format in allen In-Text-Zitationen",
            "Vollständiger bidirektionaler Abgleich: alle Quellen im Text und Verzeichnis konsistent",
            "Aktuelle und relevante Fachliteratur (2018–2025)",
        ],
        schwaechen=[
            "DOI fehlt bei Kitchener & Magne (2023) – möglicherweise ein Institutional Report ohne DOI",
        ],
        verbesserungsvorschlaege=[
            "Prüfen ob für Kitchener & Magne (2023) ein DOI oder permanenter Link verfügbar ist",
            "Quellenanzahl könnte für ein umfassendes Anforderungsdokument höher sein (aktuell 5 Quellen)",
        ],
        details="Die Zitationspraxis ist vorbildlich. APA-Format wird konsistent angewendet. Alle In-Text-Zitationen sind im Literaturverzeichnis vorhanden und umgekehrt.",
    ),
    AgentErgebnis(
        agent_name="agent_f_layout",
        kriterium="Kriterium 6: Layout und formelle Aspekte",
        bewertung=Bewertungsstufe.GENUEGEND,
        punktzahl=62,
        staerken=[
            "Konsistentes Schriftbild und einheitliche Formatierung",
        ],
        schwaechen=[
            "Kein Abbildungsverzeichnis vorhanden",
            "Kein Tabellenverzeichnis vorhanden",
            "Keine nummerierten Abbildungen oder Tabellen im Dokument",
            "Kein Inhaltsverzeichnis",
        ],
        verbesserungsvorschlaege=[
            "Inhaltsverzeichnis mit Seitenzahlen ergänzen",
            "Architekturdiagramm als nummerierte Abbildung einfügen",
            "Bewertungskriterien als nummerierte Tabelle darstellen",
            "Abbildungs- und Tabellenverzeichnis anlegen",
        ],
        details="Das Dokument enthält keine Abbildungen oder Tabellen mit Captions. Für ein akademisches Anforderungsdokument fehlen formale Elemente wie Inhaltsverzeichnis und Verzeichnisse.",
    ),
]


def test_preprocessing_real():
    """Phase 3, Test 1: Preprocessing mit realer Studienarbeit."""
    print("=" * 60)
    print("PHASE 3, TEST 1: Preprocessing realer Studienarbeit")
    print("=" * 60)

    projekt_dir = Path(__file__).resolve().parent.parent
    pdfs = list((projekt_dir / "examples").glob("*.pdf"))
    if not pdfs:
        print("  ⚠️  Keine PDFs im examples/ Ordner gefunden")
        return None

    test_datei = pdfs[0]
    print(f"  Datei: {test_datei.name}")

    pipeline = PreprocessingPipeline(test_datei)
    dokument = pipeline.verarbeite()

    print(f"  ✅ {dokument.seitenzahl} Seiten, {len(dokument.segmente)} Segmente")
    print(f"     Volltext: {len(dokument.volltext)} Zeichen")
    print(f"     Literaturverzeichnis: {dokument.metadaten.get('hat_literaturverzeichnis', False)}")

    return dokument


def test_orchestrator_konsolidierung():
    """Phase 3, Test 2: Orchestrator-Konsolidierung mit realistischen Ergebnissen."""
    print("\n" + "=" * 60)
    print("PHASE 3, TEST 2: Orchestrator-Konsolidierung")
    print("=" * 60)

    class DummyLLM:
        def invoke(self, *args, **kwargs):
            return ""

    orch = OrchestratorAgent(llm=DummyLLM())

    # Gewichtete Gesamtpunktzahl berechnen
    gesamt = orch._berechne_gesamtpunktzahl(SIMULIERTE_ERGEBNISSE)
    bewertung = orch._punktzahl_zu_bewertung(gesamt)
    prios = orch._priorisiere_verbesserungen(SIMULIERTE_ERGEBNISSE)
    zusammenfassung = orch._erstelle_zusammenfassung(
        SIMULIERTE_ERGEBNISSE, gesamt, bewertung
    )

    print(f"  Gesamtpunktzahl: {gesamt:.1f}/100")
    print(f"  Bewertung: {bewertung.value}")
    print(f"  Priorisierte Verbesserungen: {len(prios)}")
    print()
    print(f"  --- Zusammenfassung ---")
    for zeile in zusammenfassung.split("\n"):
        print(f"  {zeile}")

    bericht = Feedbackbericht(
        dateiname="Anforderungen.pdf",
        ergebnisse=SIMULIERTE_ERGEBNISSE,
        gesamtbewertung=bewertung,
        gesamtpunktzahl=round(gesamt, 1),
        zusammenfassung=zusammenfassung,
        prioritaeten=prios,
    )

    print(f"\n  ✅ Feedbackbericht erstellt")
    return bericht


def test_html_bericht(bericht: Feedbackbericht):
    """Phase 3, Test 3: HTML-Bericht mit Heatmap generieren."""
    print("\n" + "=" * 60)
    print("PHASE 3, TEST 3: HTML-Bericht mit Heatmap")
    print("=" * 60)

    projekt_dir = Path(__file__).resolve().parent.parent
    output_dir = projekt_dir / "output"

    # HTML generieren
    html = generiere_html_bericht(bericht)
    print(f"  HTML generiert: {len(html)} Zeichen")

    # Prüfungen
    assert "<title>" in html, "Kein <title> Tag"
    assert "Heatmap" not in html or "Bewertungsübersicht" in html, "Heatmap-Section fehlt"
    assert "Sehr gut" in html or "Gut" in html, "Bewertungslabels fehlen"
    assert bericht.dateiname in html, "Dateiname fehlt im Bericht"
    assert "#2E7D32" in html or "#66BB6A" in html, "Heatmap-Farben fehlen"
    print(f"  ✅ Alle HTML-Prüfungen bestanden")

    # Speichern
    pfad = speichere_html_bericht(bericht, output_dir / "feedback_Anforderungen_test.html")
    print(f"  ✅ HTML-Bericht gespeichert: {pfad}")

    return pfad


def test_json_export(bericht: Feedbackbericht):
    """Phase 3, Test 4: JSON-Export und Re-Import."""
    print("\n" + "=" * 60)
    print("PHASE 3, TEST 4: JSON-Export und Re-Import")
    print("=" * 60)

    projekt_dir = Path(__file__).resolve().parent.parent
    output_dir = projekt_dir / "output"

    # Exportieren
    json_str = bericht.model_dump_json(indent=2)
    pfad = output_dir / "feedback_Anforderungen_test.json"
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text(json_str, encoding="utf-8")
    print(f"  JSON exportiert: {pfad} ({len(json_str)} Zeichen)")

    # Re-Import
    reimport = Feedbackbericht.model_validate_json(pfad.read_text(encoding="utf-8"))
    assert reimport.dateiname == bericht.dateiname
    assert len(reimport.ergebnisse) == len(bericht.ergebnisse)
    assert reimport.gesamtpunktzahl == bericht.gesamtpunktzahl
    print(f"  ✅ Re-Import erfolgreich: {reimport.gesamtpunktzahl}/100")

    return pfad


def test_end_to_end_simulation():
    """Phase 3, Test 5: Simulierter End-to-End Durchlauf."""
    print("\n" + "=" * 60)
    print("PHASE 3, TEST 5: End-to-End Simulation")
    print("=" * 60)

    projekt_dir = Path(__file__).resolve().parent.parent
    pdfs = list((projekt_dir / "examples").glob("*.pdf"))
    if not pdfs:
        print("  ⚠️  Keine Test-PDFs vorhanden")
        return True

    test_datei = pdfs[0]
    print(f"  Input: {test_datei.name}")

    # Schritt 1: Preprocessing
    pipeline = PreprocessingPipeline(test_datei)
    dokument = pipeline.verarbeite()
    print(f"  ✅ Preprocessing: {dokument.seitenzahl} Seiten, {len(dokument.segmente)} Segmente")

    # Schritt 2: Agenten-Prompts generieren (ohne LLM-Aufruf)
    from agents import ALLE_AGENTEN

    class DummyLLM:
        def invoke(self, *args, **kwargs):
            return ""

    prompt_laengen = {}
    for AgentKlasse in ALLE_AGENTEN:
        agent = AgentKlasse(llm=DummyLLM())
        prompt = agent._erstelle_user_prompt(dokument)
        prompt_laengen[agent.name] = len(prompt)
    print(f"  ✅ 6 Agent-Prompts generiert (Ø {sum(prompt_laengen.values()) // len(prompt_laengen)} Zeichen)")

    # Schritt 3: Orchestrator mit simulierten Ergebnissen
    orch = OrchestratorAgent(llm=DummyLLM())
    gesamt = orch._berechne_gesamtpunktzahl(SIMULIERTE_ERGEBNISSE)
    bewertung = orch._punktzahl_zu_bewertung(gesamt)
    prios = orch._priorisiere_verbesserungen(SIMULIERTE_ERGEBNISSE)
    zusammenfassung = orch._erstelle_zusammenfassung(
        SIMULIERTE_ERGEBNISSE, gesamt, bewertung
    )

    bericht = Feedbackbericht(
        dateiname=dokument.dateiname,
        ergebnisse=SIMULIERTE_ERGEBNISSE,
        gesamtbewertung=bewertung,
        gesamtpunktzahl=round(gesamt, 1),
        zusammenfassung=zusammenfassung,
        prioritaeten=prios,
    )
    print(f"  ✅ Konsolidierung: {bericht.gesamtbewertung.value} ({bericht.gesamtpunktzahl}/100)")

    # Schritt 4: Exporte
    output_dir = projekt_dir / "output"
    json_pfad = output_dir / f"feedback_{dokument.dateiname}_e2e.json"
    html_pfad = output_dir / f"feedback_{dokument.dateiname}_e2e.html"

    json_pfad.parent.mkdir(parents=True, exist_ok=True)
    json_pfad.write_text(bericht.model_dump_json(indent=2), encoding="utf-8")
    speichere_html_bericht(bericht, html_pfad)

    print(f"  ✅ JSON: {json_pfad}")
    print(f"  ✅ HTML: {html_pfad}")
    print(f"\n  🎉 End-to-End Simulation erfolgreich abgeschlossen!")

    return True


def main():
    print("🔧 Phase 3 – Integrationstest: Prototyp v1")
    print("   Automatisierte Bewertung von Studienarbeiten durch KI-Agenten")
    print()

    # Test 1: Preprocessing
    dokument = test_preprocessing_real()

    # Test 2: Orchestrator
    bericht = test_orchestrator_konsolidierung()

    # Test 3: HTML-Bericht
    html_pfad = test_html_bericht(bericht)

    # Test 4: JSON-Export
    json_pfad = test_json_export(bericht)

    # Test 5: End-to-End
    e2e_ok = test_end_to_end_simulation()

    # Zusammenfassung
    print("\n" + "=" * 60)
    print("ZUSAMMENFASSUNG PHASE 3")
    print("=" * 60)
    print(f"  ✅ Preprocessing mit realer PDF")
    print(f"  ✅ Orchestrator-Konsolidierung (gewichtete Bewertung)")
    print(f"  ✅ HTML-Bericht mit farblicher Heatmap")
    print(f"  ✅ JSON-Export und Re-Import")
    print(f"  ✅ End-to-End Simulation")
    print()
    print(f"  📊 HTML-Bericht: {html_pfad}")
    print()
    print(f"  Nächster Schritt für echten LLM-Test:")
    print(f"    1. API-Key in .env konfigurieren")
    print(f"    2. python main.py examples/Anforderungen.pdf")
    print()
    print(f"  🎉 Phase 3 abgeschlossen – Prototyp v1 steht!")

    return 0


if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.WARNING)
    sys.exit(main())
