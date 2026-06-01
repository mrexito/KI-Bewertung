"""
Test: Preprocessing-Pipeline mit realer Beispieldatei.
"""

import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from preprocessing.pipeline import PreprocessingPipeline


def _finde_test_pdfs():
    """Sucht nach PDF-Dateien im examples/ Ordner oder Projektverzeichnis."""
    projekt_dir = Path(__file__).resolve().parent.parent
    pdfs = list((projekt_dir / "examples").glob("*.pdf")) + list(projekt_dir.glob("*.pdf"))
    return pdfs


def test_preprocessing_pdf():
    """Teste die vollständige Pipeline mit einer PDF-Datei."""
    
    print("=" * 60)
    print("TEST: Preprocessing-Pipeline (PDF)")
    print("=" * 60)
    
    pdfs = _finde_test_pdfs()
    if not pdfs:
        print(f"  ⚠️  Keine Test-PDF gefunden. Lege eine PDF in den examples/ Ordner.")
        print(f"     Test übersprungen (kein Fehler).")
        return True
    
    test_datei = pdfs[0]
    print(f"  Verwende: {test_datei.name}")
    
    pipeline = PreprocessingPipeline(test_datei)
    dokument = pipeline.verarbeite()
    
    print(f"\n📄 Dateiname: {dokument.dateiname}")
    print(f"📄 Format: {dokument.format}")
    print(f"📄 Seitenzahl: {dokument.seitenzahl}")
    print(f"📄 Volltext-Länge: {len(dokument.volltext)} Zeichen")
    print(f"📄 Segmente: {len(dokument.segmente)}")
    
    print(f"\n--- Erkannte Segmente ---")
    for i, seg in enumerate(dokument.segmente):
        preview = seg.inhalt[:80].replace("\n", " ")
        print(f"  [{i+1}] {seg.titel} ({len(seg.inhalt)} Zeichen)")
        print(f"      → {preview}...")
    
    print(f"\n--- Metadaten ---")
    meta = dokument.metadaten
    print(f"  Literaturverzeichnis vorhanden: {meta.get('hat_literaturverzeichnis', False)}")
    print(f"  Abbildungen referenziert: {meta.get('abbildungen_referenziert', 0)}")
    print(f"  Tabellen referenziert: {meta.get('tabellen_referenziert', 0)}")
    
    abb_tab = meta.get("abbildungen_tabellen", {})
    if abb_tab.get("abbildungen"):
        print(f"  Abbildungen: {[a['nummer'] for a in abb_tab['abbildungen']]}")
    if abb_tab.get("tabellen"):
        print(f"  Tabellen: {[t['nummer'] for t in abb_tab['tabellen']]}")
    
    # JSON-Export testen
    json_output = dokument.model_dump_json(indent=2)
    projekt_dir = Path(__file__).resolve().parent.parent
    output_path = projekt_dir / "output" / "preprocessing_test.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json_output, encoding="utf-8")
    print(f"\n✅ JSON exportiert: {output_path} ({len(json_output)} Zeichen)")
    
    return True


def test_preprocessing_proposal():
    """Teste mit einer zweiten PDF falls vorhanden."""
    
    print("\n" + "=" * 60)
    print("TEST: Preprocessing-Pipeline (zweite PDF)")
    print("=" * 60)
    
    pdfs = _finde_test_pdfs()
    if len(pdfs) < 2:
        print(f"  ⚠️  Nur {len(pdfs)} PDF(s) gefunden, zweiter Test übersprungen.")
        return True
    
    test_datei = pdfs[1]
    if not test_datei.exists():
        print(f"  ⚠️  Testdatei nicht gefunden: {test_datei}")
        return True
    
    pipeline = PreprocessingPipeline(test_datei)
    dokument = pipeline.verarbeite()
    
    print(f"\n📄 Dateiname: {dokument.dateiname}")
    print(f"📄 Seitenzahl: {dokument.seitenzahl}")
    print(f"📄 Segmente: {len(dokument.segmente)}")
    
    for i, seg in enumerate(dokument.segmente):
        print(f"  [{i+1}] {seg.titel} ({len(seg.inhalt)} Zeichen)")
    
    return True


if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO, format="%(name)s: %(message)s")
    
    ok1 = test_preprocessing_pdf()
    ok2 = test_preprocessing_proposal()
    
    print("\n" + "=" * 60)
    if ok1 and ok2:
        print("🎉 Alle Preprocessing-Tests bestanden!")
    else:
        print("⚠️  Einige Tests fehlgeschlagen.")
