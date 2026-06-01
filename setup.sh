#!/bin/bash
# ============================================================
# Setup-Skript: Lokale Installation
# Automatisierte Bewertung von Studienarbeiten durch KI-Agenten
# ============================================================

set -e

echo "🔧 Setup: KI-Bewertungssystem"
echo "=============================="

# 1. Python-Version prüfen
echo ""
echo "1. Python-Version prüfen..."
python3 --version || { echo "❌ Python 3 nicht gefunden. Bitte installieren."; exit 1; }

# 2. Virtuelle Umgebung erstellen
echo ""
echo "2. Virtuelle Umgebung erstellen..."
if [ ! -d ".venv" ]; then
    python3 -m venv .venv
    echo "   ✅ .venv erstellt"
else
    echo "   ✅ .venv existiert bereits"
fi

# 3. Aktivieren
source .venv/bin/activate
echo "   ✅ .venv aktiviert"

# 4. Abhängigkeiten installieren (OHNE LangFlow)
echo ""
echo "3. Kernabhängigkeiten installieren..."
pip install --upgrade pip -q
pip install -r requirements.txt -q
echo "   ✅ Alle Kernpakete installiert"

# 5. .env erstellen falls nicht vorhanden
echo ""
echo "4. Konfiguration..."
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "   ⚠️  .env erstellt aus .env.example"
    echo "   ➡️  Bitte API-Key in .env eintragen!"
else
    echo "   ✅ .env vorhanden"
fi

# 6. Output-Verzeichnis
mkdir -p output
echo "   ✅ Output-Verzeichnis bereit"

# 7. Verifikationstest ausführen
echo ""
echo "5. Verifikationstest..."
python3 tests/test_setup.py

echo ""
echo "=============================="
echo "Setup abgeschlossen!"
echo ""
echo "Nächste Schritte:"
echo "  1. API-Key in .env eintragen"
echo "  2. Bewertung starten: python main.py arbeit.pdf"
echo ""
echo "Optional – LangFlow (visuelle Pipeline):"
echo "  pip install langflow"
echo "  python -m langflow run"
echo "  → http://127.0.0.1:7860"
echo ""
