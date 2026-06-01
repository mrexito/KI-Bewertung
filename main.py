"""
Haupteinstiegspunkt: Automatisierte Bewertung von Studienarbeiten.
Führt die komplette Pipeline aus: Preprocessing → Agenten → Feedbackbericht.

Verwendung:
    python main.py <pfad_zur_studienarbeit.pdf>
    python main.py examples/test_arbeit.pdf --output ./output
"""

import sys
import argparse
import logging
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config.settings import settings
from preprocessing.pipeline import PreprocessingPipeline
from orchestrator.orchestrator import OrchestratorAgent


def main():
    parser = argparse.ArgumentParser(
        description="KI-gestützte Bewertung von Studienarbeiten"
    )
    parser.add_argument(
        "datei",
        type=str,
        help="Pfad zur Studienarbeit (PDF oder DOCX)"
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        help="Output-Verzeichnis für den Feedbackbericht"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Ausführliche Ausgabe"
    )
    args = parser.parse_args()

    # Logging konfigurieren
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
        datefmt="%H:%M:%S"
    )

    dateipfad = Path(args.datei)
    if not dateipfad.exists():
        print(f"❌ Datei nicht gefunden: {dateipfad}")
        sys.exit(1)

    print("=" * 60)
    print("📚 KI-Bewertungssystem für Studienarbeiten")
    print(f"   Datei: {dateipfad.name}")
    print(f"   LLM: {settings.llm.provider} / {settings.llm.model}")
    print("=" * 60)

    # Schritt 1: Preprocessing
    print("\n🔄 Schritt 1: Preprocessing...")
    pipeline = PreprocessingPipeline(dateipfad)
    dokument = pipeline.verarbeite()
    print(
        f"   ✅ {dokument.seitenzahl} Seiten, "
        f"{len(dokument.segmente)} Segmente, "
        f"{len(dokument.volltext)} Zeichen"
    )

    # Schritt 2: Bewertung durch Orchestrator
    print("\n🤖 Schritt 2: Bewertung durch 6 Agenten...")
    orchestrator = OrchestratorAgent()
    bericht = orchestrator.bewerte(dokument)

    # Schritt 3: Ergebnis ausgeben
    print("\n" + "=" * 60)
    print("📋 FEEDBACKBERICHT")
    print("=" * 60)
    print(bericht.zusammenfassung)

    if bericht.prioritaeten:
        print("\n🎯 Top-Verbesserungsvorschläge:")
        for i, prio in enumerate(bericht.prioritaeten[:5], 1):
            print(f"   {i}. {prio}")

    # Schritt 4: Exportieren
    output_dir = Path(args.output) if args.output else settings.output_dir
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    pfad_json = orchestrator.exportiere_json(bericht, pfad=output_dir / (
        f"feedback_{dateipfad.stem}_{timestamp}.json"
    ))
    pfad_html = orchestrator.exportiere_html(bericht, pfad=output_dir / (
        f"feedback_{dateipfad.stem}_{timestamp}.html"
    ))
    print(f"\n💾 JSON-Bericht: {pfad_json}")
    print(f"📊 HTML-Bericht mit Heatmap: {pfad_html}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
