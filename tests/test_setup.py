"""
Phase 1 – Verifikationstest
Prüft, ob alle Abhängigkeiten korrekt installiert sind und
die Grundkomponenten funktionieren.

Ausführen: python tests/test_setup.py
"""

import sys
from pathlib import Path

# Projektverzeichnis zum Pfad hinzufügen
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def test_imports():
    """Teste ob alle nötigen Pakete importiert werden können."""
    print("=" * 60)
    print("TEST 1: Import-Prüfung")
    print("=" * 60)
    
    pakete = {
        "langchain": None,
        "langchain_core": None,
        "langchain_community": None,
        "pypdf": None,
        "pdfplumber": None,
        "docx": None,
        "pydantic": None,
        "tiktoken": None,
    }
    
    alle_ok = True
    for paket in pakete:
        try:
            mod = __import__(paket)
            version = getattr(mod, "__version__", "OK")
            print(f"  ✅ {paket}: {version}")
        except ImportError as e:
            print(f"  ❌ {paket}: FEHLT ({e})")
            alle_ok = False
    
    return alle_ok


def test_config():
    """Teste ob die Konfiguration geladen werden kann."""
    print("\n" + "=" * 60)
    print("TEST 2: Konfiguration")
    print("=" * 60)
    
    try:
        from config.settings import settings
        print(f"  ✅ Settings geladen")
        print(f"     LLM Provider: {settings.llm.provider}")
        print(f"     LLM Model: {settings.llm.model}")
        print(f"     Agenten definiert: {len(settings.agents)}")
        for agent in settings.agents:
            status = "🟢" if agent.enabled else "🔴"
            print(f"     {status} {agent.name}: {agent.kriterium}")
        print(f"     Output-Verzeichnis: {settings.output_dir}")
        print(f"     Max. Verarbeitungszeit: {settings.max_processing_time_seconds}s")
        return True
    except Exception as e:
        print(f"  ❌ Fehler: {e}")
        return False


def test_datenmodelle():
    """Teste ob die Datenmodelle korrekt funktionieren."""
    print("\n" + "=" * 60)
    print("TEST 3: Datenmodelle")
    print("=" * 60)
    
    try:
        from config.models import (
            DokumentInput, TextSegment, AgentErgebnis, 
            Feedbackbericht, Bewertungsstufe
        )
        
        # Testdokument erstellen
        doc = DokumentInput(
            dateiname="test_arbeit.pdf",
            format="pdf",
            volltext="Dies ist ein Testtext für die Verifikation.",
            segmente=[
                TextSegment(titel="Einleitung", inhalt="Testinhalt Einleitung"),
                TextSegment(titel="Hauptteil", inhalt="Testinhalt Hauptteil"),
            ],
            seitenzahl=10
        )
        print(f"  ✅ DokumentInput erstellt: {doc.dateiname} ({doc.seitenzahl} Seiten)")
        
        # Agent-Ergebnis erstellen
        ergebnis = AgentErgebnis(
            agent_name="agent_a_grammatik",
            kriterium="Kriterium 1: Sprache und Grammatik",
            bewertung=Bewertungsstufe.GUT,
            punktzahl=78.5,
            staerken=["Korrekte Fachterminologie"],
            schwaechen=["Vereinzelte Kommafehler"],
            verbesserungsvorschlaege=["Kommasetzung bei Nebensätzen prüfen"]
        )
        print(f"  ✅ AgentErgebnis erstellt: {ergebnis.bewertung.value} ({ergebnis.punktzahl})")
        
        # Feedbackbericht erstellen
        bericht = Feedbackbericht(
            dateiname="test_arbeit.pdf",
            ergebnisse=[ergebnis],
            gesamtbewertung=Bewertungsstufe.GUT,
            gesamtpunktzahl=78.5,
            zusammenfassung="Test-Zusammenfassung"
        )
        print(f"  ✅ Feedbackbericht erstellt: {bericht.gesamtbewertung.value}")
        
        # JSON-Serialisierung testen
        json_str = bericht.model_dump_json(indent=2)
        print(f"  ✅ JSON-Serialisierung: {len(json_str)} Zeichen")
        
        return True
    except Exception as e:
        print(f"  ❌ Fehler: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_pdf_extraktion():
    """Teste ob PDF-Dateien gelesen werden können."""
    print("\n" + "=" * 60)
    print("TEST 4: PDF-Extraktion")
    print("=" * 60)
    
    try:
        from pypdf import PdfReader
        import pdfplumber
        
        # Teste mit einer PDF falls vorhanden (im examples/ Ordner oder Arbeitsverzeichnis)
        projekt_dir = Path(__file__).resolve().parent.parent
        test_pdf = projekt_dir / "examples" / "test.pdf"
        # Fallback: Suche nach irgendeiner PDF im Projektordner
        if not test_pdf.exists():
            pdfs = list(projekt_dir.glob("*.pdf")) + list(projekt_dir.glob("examples/*.pdf"))
            test_pdf = pdfs[0] if pdfs else test_pdf
        if test_pdf.exists():
            # pypdf
            reader = PdfReader(str(test_pdf))
            print(f"  ✅ pypdf: {len(reader.pages)} Seiten gelesen")
            text_preview = reader.pages[0].extract_text()[:100]
            print(f"     Vorschau: {text_preview}...")
            
            # pdfplumber
            with pdfplumber.open(str(test_pdf)) as pdf:
                print(f"  ✅ pdfplumber: {len(pdf.pages)} Seiten gelesen")
            
            return True
        else:
            print(f"  ⚠️  Test-PDF nicht gefunden: {test_pdf}")
            return True  # Kein Fehler, nur keine Testdatei
    except Exception as e:
        print(f"  ❌ Fehler: {e}")
        return False


def test_docx_extraktion():
    """Teste ob DOCX-Dateien verarbeitet werden können."""
    print("\n" + "=" * 60)
    print("TEST 5: DOCX-Verarbeitung")
    print("=" * 60)
    
    try:
        from docx import Document
        
        # Erstelle ein Test-DOCX
        doc = Document()
        doc.add_heading("Testarbeit", level=1)
        doc.add_paragraph("Dies ist ein Testabsatz.")
        
        test_path = Path(__file__).resolve().parent / "test_output.docx"
        doc.save(str(test_path))
        
        # Lese es wieder ein
        doc2 = Document(str(test_path))
        text = "\n".join([p.text for p in doc2.paragraphs])
        print(f"  ✅ DOCX erstellt und gelesen: {len(text)} Zeichen")
        
        # Aufräumen
        test_path.unlink()
        return True
    except Exception as e:
        print(f"  ❌ Fehler: {e}")
        return False


def test_langchain_chain():
    """Teste ob eine einfache LangChain-Chain erstellt werden kann."""
    print("\n" + "=" * 60)
    print("TEST 6: LangChain-Chain (ohne API-Aufruf)")
    print("=" * 60)
    
    try:
        from langchain_core.prompts import ChatPromptTemplate
        from langchain_core.output_parsers import StrOutputParser
        
        # Erstelle einen Test-Prompt-Template
        prompt = ChatPromptTemplate.from_messages([
            ("system", "Du bist ein akademischer Bewertungsassistent. "
                       "Analysiere den folgenden Text nach dem Kriterium: {kriterium}"),
            ("user", "Text: {text}")
        ])
        
        # Chain definieren (ohne LLM - nur Struktur testen)
        parser = StrOutputParser()
        
        # Prompt formatieren testen
        formatted = prompt.format_messages(
            kriterium="Sprache und Grammatik",
            text="Dies ist ein Beispieltext."
        )
        print(f"  ✅ ChatPromptTemplate erstellt: {len(formatted)} Messages")
        print(f"     System: {formatted[0].content[:80]}...")
        print(f"     User: {formatted[1].content[:80]}...")
        
        print(f"\n  ⚠️  LLM-Aufruf übersprungen (API-Key in .env konfigurieren)")
        print(f"     Nach Konfiguration: Chain = prompt | llm | parser")
        
        return True
    except Exception as e:
        print(f"  ❌ Fehler: {e}")
        return False


def main():
    print("🔧 Phase 1 – Setup-Verifikation")
    print("   Automatisierte Bewertung von Studienarbeiten durch KI-Agenten")
    print("   BFH – Cyril Schlup")
    print()
    
    ergebnisse = {
        "Imports": test_imports(),
        "Konfiguration": test_config(),
        "Datenmodelle": test_datenmodelle(),
        "PDF-Extraktion": test_pdf_extraktion(),
        "DOCX-Verarbeitung": test_docx_extraktion(),
        "LangChain-Chain": test_langchain_chain(),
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
        print("🎉 Phase 1 Setup erfolgreich! Bereit für Phase 2.")
    else:
        print("⚠️  Einige Tests fehlgeschlagen. Bitte Fehler beheben.")
    
    return 0 if alle_bestanden else 1


if __name__ == "__main__":
    sys.exit(main())
