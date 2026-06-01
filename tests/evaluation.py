"""
Phase 4 – Evaluations-Framework

Werkzeuge zur systematischen Evaluation des Bewertungssystems:
1. Einzelbewertung mit detailliertem Protokoll
2. Konsistenztest: Gleiche Arbeit mehrfach bewerten, Varianz messen
3. Vergleichstest: Mehrere Arbeiten bewerten und Ergebnisse vergleichen

Verwendung:
    python -m tests.evaluation bewerte beispiel.pdf
    python -m tests.evaluation konsistenz beispiel.pdf --runs 3
    python -m tests.evaluation vergleich ordner_mit_pdfs/
"""

import sys
import json
import time
import argparse
import statistics
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.models import Feedbackbericht, AgentErgebnis, Bewertungsstufe
from preprocessing.pipeline import PreprocessingPipeline
from orchestrator.orchestrator import OrchestratorAgent
from orchestrator.bericht import speichere_html_bericht


def bewerte_arbeit(dateipfad: Path, verbose: bool = False) -> Feedbackbericht:
    """Führt eine vollständige Bewertung durch und gibt den Bericht zurück."""
    print(f"\n{'='*60}")
    print(f"Bewertung: {dateipfad.name}")
    print(f"{'='*60}")

    # Preprocessing
    t0 = time.time()
    pipeline = PreprocessingPipeline(dateipfad)
    dokument = pipeline.verarbeite()
    t_pre = time.time() - t0
    print(f"  Preprocessing: {dokument.seitenzahl} Seiten, "
          f"{len(dokument.segmente)} Segmente ({t_pre:.1f}s)")

    # Bewertung
    t0 = time.time()
    orchestrator = OrchestratorAgent()
    bericht = orchestrator.bewerte(dokument)
    t_eval = time.time() - t0
    print(f"  Bewertung: {t_eval:.1f}s")

    # Ergebnis
    print(f"\n  Gesamtergebnis: {bericht.gesamtpunktzahl}/100 "
          f"({bericht.gesamtbewertung.value if bericht.gesamtbewertung else '?'})")

    for e in bericht.ergebnisse:
        if e.fehler:
            print(f"  ❌ {e.kriterium}: FEHLER – {e.fehler[:80]}")
        elif e.punktzahl is not None:
            print(f"  {'✅' if e.punktzahl >= 50 else '⚠️'} {e.kriterium}: "
                  f"{e.punktzahl:.0f}/100")
        else:
            print(f"  ⚠️  {e.kriterium}: keine Punktzahl")

    if verbose and bericht.prioritaeten:
        print(f"\n  Top-Verbesserungen:")
        for i, p in enumerate(bericht.prioritaeten[:5], 1):
            print(f"    {i}. {p}")

    # Fehlerquote
    fehler = sum(1 for e in bericht.ergebnisse if e.fehler)
    if fehler > 0:
        print(f"\n  ⚠️  {fehler} von {len(bericht.ergebnisse)} Agenten mit Fehler")

    return bericht


def konsistenztest(dateipfad: Path, runs: int = 3):
    """Bewertet dieselbe Arbeit mehrfach und misst die Varianz."""
    print(f"\n{'='*60}")
    print(f"KONSISTENZTEST: {dateipfad.name} ({runs} Durchläufe)")
    print(f"{'='*60}")

    berichte = []
    for i in range(runs):
        print(f"\n--- Durchlauf {i+1}/{runs} ---")
        bericht = bewerte_arbeit(dateipfad)
        berichte.append(bericht)

    # Analyse
    print(f"\n{'='*60}")
    print(f"KONSISTENZANALYSE")
    print(f"{'='*60}")

    # Gesamtpunktzahl
    gesamt_werte = [b.gesamtpunktzahl for b in berichte if b.gesamtpunktzahl]
    if len(gesamt_werte) >= 2:
        mean = statistics.mean(gesamt_werte)
        stdev = statistics.stdev(gesamt_werte)
        spread = max(gesamt_werte) - min(gesamt_werte)
        print(f"\n  Gesamtpunktzahl:")
        print(f"    Werte:    {[f'{v:.1f}' for v in gesamt_werte]}")
        print(f"    Mittel:   {mean:.1f}")
        print(f"    Stdabw:   {stdev:.1f}")
        print(f"    Spanne:   {spread:.1f}")
        print(f"    Konsistenz: {'✅ gut' if stdev < 5 else '⚠️ mässig' if stdev < 10 else '❌ schlecht'} (σ={stdev:.1f})")

    # Pro Kriterium
    print(f"\n  Pro Kriterium:")
    agent_names = set()
    for b in berichte:
        for e in b.ergebnisse:
            agent_names.add(e.agent_name)

    for name in sorted(agent_names):
        werte = []
        kriterium = ""
        for b in berichte:
            for e in b.ergebnisse:
                if e.agent_name == name and e.punktzahl is not None:
                    werte.append(e.punktzahl)
                    kriterium = e.kriterium

        if len(werte) >= 2:
            mean = statistics.mean(werte)
            stdev = statistics.stdev(werte)
            print(f"    {kriterium}: μ={mean:.1f}, σ={stdev:.1f} "
                  f"{'✅' if stdev < 5 else '⚠️' if stdev < 10 else '❌'}")

    return berichte


def vergleichstest(ordner: Path):
    """Bewertet alle PDFs in einem Ordner und vergleicht die Ergebnisse."""
    pdfs = sorted(ordner.glob("*.pdf"))
    if not pdfs:
        print(f"Keine PDFs gefunden in: {ordner}")
        return

    print(f"\n{'='*60}")
    print(f"VERGLEICHSTEST: {len(pdfs)} Arbeiten in {ordner}")
    print(f"{'='*60}")

    berichte = {}
    for pdf in pdfs:
        try:
            bericht = bewerte_arbeit(pdf)
            berichte[pdf.name] = bericht
        except Exception as e:
            print(f"  ❌ {pdf.name}: {e}")

    # Vergleichstabelle
    if berichte:
        print(f"\n{'='*60}")
        print(f"VERGLEICH")
        print(f"{'='*60}")
        print(f"{'Datei':<35} {'Gesamt':>7} {'Gramm':>6} {'Stil':>6} {'Struk':>6} {'Inhalt':>6} {'Zitat':>6} {'Layout':>6}")
        print("-" * 90)

        for name, b in berichte.items():
            werte = {}
            for e in b.ergebnisse:
                short = e.agent_name.split("_")[-1][:5]
                werte[short] = f"{e.punktzahl:.0f}" if e.punktzahl else "ERR"

            gesamt = f"{b.gesamtpunktzahl:.1f}" if b.gesamtpunktzahl else "?"
            print(f"  {name:<33} {gesamt:>7} "
                  f"{werte.get('gramm', '?'):>6} {werte.get('stil', '?'):>6} "
                  f"{werte.get('struk', '?'):>6} {werte.get('inhal', '?'):>6} "
                  f"{werte.get('zitat', '?'):>6} {werte.get('layou', '?'):>6}")

    return berichte


def exportiere_ergebnisse(berichte: dict | list, output_dir: Path):
    """Exportiert alle Berichte als JSON und HTML."""
    output_dir.mkdir(parents=True, exist_ok=True)

    if isinstance(berichte, list):
        berichte = {f"run_{i+1}": b for i, b in enumerate(berichte)}

    for name, bericht in berichte.items():
        ts = bericht.datum.strftime('%Y%m%d_%H%M%S')
        stem = bericht.dateiname.replace(".pdf", "").replace(".docx", "")

        json_pfad = output_dir / f"eval_{stem}_{name}_{ts}.json"
        json_pfad.write_text(bericht.model_dump_json(indent=2), encoding="utf-8")

        html_pfad = output_dir / f"eval_{stem}_{name}_{ts}.html"
        speichere_html_bericht(bericht, html_pfad)

    print(f"\n  Exportiert: {len(berichte)} Berichte → {output_dir}")


def main():
    parser = argparse.ArgumentParser(description="Evaluations-Framework")
    sub = parser.add_subparsers(dest="command")

    # bewerte
    p_bewerte = sub.add_parser("bewerte", help="Einzelne Arbeit bewerten")
    p_bewerte.add_argument("datei", type=str)
    p_bewerte.add_argument("--verbose", "-v", action="store_true")

    # konsistenz
    p_kons = sub.add_parser("konsistenz", help="Konsistenztest (mehrere Durchläufe)")
    p_kons.add_argument("datei", type=str)
    p_kons.add_argument("--runs", "-n", type=int, default=3)

    # vergleich
    p_vgl = sub.add_parser("vergleich", help="Mehrere Arbeiten vergleichen")
    p_vgl.add_argument("ordner", type=str)

    args = parser.parse_args()
    projekt_dir = Path(__file__).resolve().parent.parent
    output_dir = projekt_dir / "output"

    if args.command == "bewerte":
        bericht = bewerte_arbeit(Path(args.datei), verbose=args.verbose)
        exportiere_ergebnisse({"single": bericht}, output_dir)

    elif args.command == "konsistenz":
        berichte = konsistenztest(Path(args.datei), runs=args.runs)
        exportiere_ergebnisse(berichte, output_dir)

    elif args.command == "vergleich":
        berichte = vergleichstest(Path(args.ordner))
        if berichte:
            exportiere_ergebnisse(berichte, output_dir)

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
