# KI-Bewertung: Automatisierte Bewertung von Studienarbeiten durch KI-Agenten

**EPRP/CASE Praxisprojekt** | Berner Fachhochschule | BSc Digital Business & AI

Autor: Cyril Schlup | Betreuer: Raul Gimeno (IADSF) | FS 2026

---

## Überblick

Dieses System bewertet Studienarbeiten (PDF/DOCX) automatisiert nach sechs Qualitätskriterien mithilfe von sieben spezialisierten KI-Agenten. Es generiert einen strukturierten Feedbackbericht mit farblicher Heatmap.

### Architektur

```
PDF/DOCX → Preprocessing → 6 Spezialagenten → Orchestrator → JSON + HTML
```

| Agent | Kriterium | Gewichtung |
|-------|-----------|------------|
| A | Sprache und Grammatik | 15% |
| B | Stil, Kohärenz und Lesbarkeit | 15% |
| C | Struktur und Aufbau | 15% |
| D | Inhaltliche Qualität und Argumentation | 25% |
| E | Quellen, Zitation und akademische Integrität | 15% |
| F | Layout und formelle Aspekte | 15% |
| G | Orchestrator (Koordination, Konsolidierung) | — |

### Technologie-Stack

- **Framework:** LangChain 0.3.x
- **LLM:** OpenAI GPT-4o / GPT-4o-mini (konfigurierbar, Anthropic Claude als Alternative)
- **Orchestrierung:** LangFlow 1.1.x
- **Datenvalidierung:** Pydantic v2
- **PDF-Extraktion:** pypdf + pdfplumber (Fallback)
- **Python:** 3.11+

---

## Schnellstart

### 1. Repository klonen

```bash
git clone https://github.com/DEIN-USERNAME/ki-bewertung.git
cd ki-bewertung
```

### 2. Virtuelle Umgebung erstellen

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\activate.bat
```

**macOS/Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Abhängigkeiten installieren

```bash
pip install -r requirements.txt
```

### 4. API-Key konfigurieren

```bash
copy .env.example .env   # Windows
cp .env.example .env     # macOS/Linux
```

Öffne `.env` und trage deinen API-Key ein:

```env
# OpenAI (Standard)
OPENAI_API_KEY=sk-proj-dein-key-hier
OPENAI_MODEL=gpt-4o-mini

# ODER Anthropic (Alternative)
# LLM_PROVIDER=anthropic
# ANTHROPIC_API_KEY=sk-ant-dein-key-hier
# ANTHROPIC_MODEL=claude-sonnet-4-20250514
```

### 5. Bewertung starten

```bash
python main.py "Pfad/zur/Arbeit.pdf" --verbose
```

Die Ergebnisse werden im `output/`-Ordner gespeichert:
- `feedback_DATEINAME_DATUM.json` — Rohdaten
- `feedback_DATEINAME_DATUM.html` — Visueller Bericht mit Heatmap (im Browser öffnen)

---

## Erweiterte Nutzung

### Konsistenztest (gleiche Arbeit mehrmals bewerten)

```bash
python -m tests.evaluation konsistenz "Arbeit.pdf" --runs 3
```

### Vergleichstest (mehrere Arbeiten bewerten)

```bash
mkdir arbeiten
copy Arbeit1.pdf arbeiten/
copy Arbeit2.pdf arbeiten/
python -m tests.evaluation vergleich arbeiten/
```

### Setup prüfen

```bash
python tests/test_setup.py
```

---

## Projektstruktur

```
ki-bewertung/
├── agents/                 # 6 Spezialagenten + Basisklasse + Prompts
│   ├── __init__.py
│   ├── basis.py            # Abstrakte Basisklasse (LLM, Parsing, Kürzung)
│   ├── prompts.py          # Alle System-Prompts (kalibriert)
│   ├── agent_a_grammatik.py
│   ├── agent_b_stil.py
│   ├── agent_c_struktur.py
│   ├── agent_d_inhalt.py
│   ├── agent_e_zitation.py
│   └── agent_f_layout.py
├── orchestrator/           # Orchestrator + HTML-Berichtgenerator
│   ├── __init__.py
│   ├── orchestrator.py     # Agentensteuerung, Gewichtung, Retry
│   └── bericht.py          # HTML-Heatmap-Generator
├── preprocessing/          # Textextraktion + Segmentierung
│   ├── __init__.py
│   ├── extraktor.py        # PDF/DOCX-Extraktion mit Fallback
│   ├── bereinigung.py      # Textbereinigung (Kopfzeilen, Silben etc.)
│   ├── segmentierer.py     # 50+ Regex-Muster für Abschnitts-Erkennung
│   └── pipeline.py         # Preprocessing-Pipeline
├── config/                 # Konfiguration + Datenmodelle
│   ├── __init__.py
│   ├── settings.py         # .env-Loader, LLM-Konfiguration
│   └── models.py           # Pydantic-Modelle (DokumentInput, AgentErgebnis etc.)
├── tests/                  # Testsuiten + Evaluations-Framework
│   ├── test_setup.py       # Installationsprüfung
│   ├── test_preprocessing.py
│   ├── test_agenten.py
│   ├── test_integration.py
│   └── evaluation.py       # Konsistenz- und Vergleichstests
├── output/                 # Generierte Berichte (JSON + HTML)
│   └── evaluation/         # Evaluationsergebnisse Phase 4
├── examples/               # Beispiel-PDFs für Tests
├── main.py                 # Hauptprogramm (CLI)
├── requirements.txt        # Python-Abhängigkeiten
├── .env.example            # Konfigurationsvorlage
├── langflow_flow.json      # LangFlow-Pipeline-Definition
└── README.md
```

---

## Bewertungsskala

| Punktzahl | Bewertung | Farbe (Heatmap) |
|-----------|-----------|-----------------|
| 85–100 | Sehr gut | 🟢 Dunkelgrün |
| 70–84 | Gut | 🟢 Hellgrün |
| 50–69 | Genügend | 🟠 Orange |
| 0–49 | Ungenügend | 🔴 Rot |

---

## Bekannte Limitationen

- **Textkürzung:** Arbeiten über 30 Seiten werden auf 4'000 Zeichen pro Agent gekürzt (Anfang + Ende).
- **Rate-Limits:** Bei OpenAI Free Tier (30'000 TPM) werden die Agenten sequentiell ausgeführt (~2–3 Min.).
- **PDF-Extraktion:** Formatierung, Bilder und Tabellen gehen bei der Textextraktion verloren.
- **Keine Plagiatserkennung:** Das System prüft keine Plagiate.

---

## Hinweise für den Betreuer

- Die **Evaluationsergebnisse** (JSON-Dateien und HTML-Berichte) befinden sich im Ordner `output/evaluation/`.
- Der **Evaluationsbericht** (Word) ist separat verfügbar.
- Für die Ausführung wird ein **OpenAI-API-Key** benötigt (Free Tier ausreichend).
- Die **LLM-Temperatur** ist auf 0.2 gesetzt für konsistente Ergebnisse.

---

## Lizenz

Dieses Projekt wurde im Rahmen des EPRP/CASE-Moduls an der Berner Fachhochschule erstellt.
