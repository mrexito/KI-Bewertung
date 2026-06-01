"""
Feedbackbericht-Generator: Erstellt einen strukturierten HTML-Bericht
mit farblicher Heatmap, Stärken/Schwächen und Verbesserungsvorschlägen.

Gemäss Feedback Herr Gimeno:
- Gesamtnote pro Kriterium
- Stärken/Schwächen
- Konkrete Verbesserungsvorschläge
- Farbliche Heatmap
"""

import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.models import Feedbackbericht, AgentErgebnis, Bewertungsstufe


def _farbe_fuer_punktzahl(punktzahl: float | None) -> str:
    """Gibt die Heatmap-Farbe für eine Punktzahl zurück."""
    if punktzahl is None:
        return "#9E9E9E"  # Grau
    if punktzahl >= 85:
        return "#2E7D32"  # Dunkelgrün
    elif punktzahl >= 70:
        return "#66BB6A"  # Hellgrün
    elif punktzahl >= 50:
        return "#FFA726"  # Orange
    else:
        return "#E53935"  # Rot


def _farbe_text(punktzahl: float | None) -> str:
    """Textfarbe passend zum Hintergrund."""
    if punktzahl is None:
        return "#FFFFFF"
    if punktzahl >= 70:
        return "#FFFFFF"
    elif punktzahl >= 50:
        return "#1A1A1A"
    else:
        return "#FFFFFF"


def _bewertung_label(bewertung: Bewertungsstufe) -> str:
    return {
        Bewertungsstufe.SEHR_GUT: "Sehr gut",
        Bewertungsstufe.GUT: "Gut",
        Bewertungsstufe.GENUEGEND: "Genügend",
        Bewertungsstufe.UNGENUEGEND: "Ungenügend",
        Bewertungsstufe.NICHT_BEWERTET: "Nicht bewertet",
    }.get(bewertung, "?")


def _kriterium_kurz(kriterium: str) -> str:
    """Extrahiert den kurzen Kriteriumsnamen."""
    if ":" in kriterium:
        return kriterium.split(":", 1)[1].strip()
    return kriterium


def generiere_html_bericht(bericht: Feedbackbericht) -> str:
    """Generiert einen vollständigen HTML-Feedbackbericht mit Heatmap."""

    # Heatmap-Zellen
    heatmap_cells = ""
    for e in bericht.ergebnisse:
        farbe = _farbe_fuer_punktzahl(e.punktzahl)
        text_farbe = _farbe_text(e.punktzahl)
        kurz = _kriterium_kurz(e.kriterium)
        pkt = f"{e.punktzahl:.0f}" if e.punktzahl is not None else "–"
        heatmap_cells += f"""
        <div style="background:{farbe}; color:{text_farbe}; padding:16px 12px;
                    border-radius:8px; text-align:center; min-width:100px;">
            <div style="font-size:24px; font-weight:600;">{pkt}</div>
            <div style="font-size:11px; margin-top:4px; opacity:0.9;">{kurz}</div>
        </div>"""

    # Gesamtnote
    gesamt_farbe = _farbe_fuer_punktzahl(bericht.gesamtpunktzahl)
    gesamt_text_farbe = _farbe_text(bericht.gesamtpunktzahl)
    gesamt_label = _bewertung_label(bericht.gesamtbewertung) if bericht.gesamtbewertung else "–"
    gesamt_pkt = f"{bericht.gesamtpunktzahl:.1f}" if bericht.gesamtpunktzahl else "–"

    # Detailtabelle
    detail_rows = ""
    for e in bericht.ergebnisse:
        farbe = _farbe_fuer_punktzahl(e.punktzahl)
        pkt = f"{e.punktzahl:.0f}/100" if e.punktzahl is not None else "–"
        label = _bewertung_label(e.bewertung)

        staerken = "".join(f"<li>{s}</li>" for s in e.staerken) if e.staerken else "<li>–</li>"
        schwaechen = "".join(f"<li>{s}</li>" for s in e.schwaechen) if e.schwaechen else "<li>–</li>"
        vorschlaege = "".join(f"<li>{v}</li>" for v in e.verbesserungsvorschlaege) if e.verbesserungsvorschlaege else "<li>–</li>"

        fehler_hinweis = ""
        if e.fehler:
            fehler_hinweis = f'<p style="color:#E53935; font-size:13px;">Fehler: {e.fehler}</p>'

        detail_rows += f"""
        <div style="border:1px solid #E0E0E0; border-left:4px solid {farbe};
                    border-radius:8px; padding:20px; margin-bottom:16px;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
                <h3 style="margin:0; font-size:16px;">{e.kriterium}</h3>
                <span style="background:{farbe}; color:{_farbe_text(e.punktzahl)};
                             padding:4px 12px; border-radius:12px; font-weight:600;
                             font-size:14px;">{pkt} – {label}</span>
            </div>
            {fehler_hinweis}
            <div style="display:grid; grid-template-columns:1fr 1fr 1fr; gap:16px; font-size:13px;">
                <div>
                    <h4 style="color:#2E7D32; margin:0 0 6px 0; font-size:13px;">Stärken</h4>
                    <ul style="margin:0; padding-left:18px;">{staerken}</ul>
                </div>
                <div>
                    <h4 style="color:#E53935; margin:0 0 6px 0; font-size:13px;">Schwächen</h4>
                    <ul style="margin:0; padding-left:18px;">{schwaechen}</ul>
                </div>
                <div>
                    <h4 style="color:#1565C0; margin:0 0 6px 0; font-size:13px;">Verbesserungen</h4>
                    <ul style="margin:0; padding-left:18px;">{vorschlaege}</ul>
                </div>
            </div>
            {"<details style='margin-top:12px; font-size:13px;'><summary>Details</summary><p style='margin:8px 0 0 0; color:#555;'>" + e.details + "</p></details>" if e.details else ""}
        </div>"""

    # Priorisierte Verbesserungen
    prio_items = ""
    for i, p in enumerate(bericht.prioritaeten[:8], 1):
        prio_items += f"<li>{p}</li>"

    return f"""<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Feedbackbericht – {bericht.dateiname}</title>
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
               color: #1A1A1A; max-width: 900px; margin: 0 auto; padding: 32px 24px;
               background: #FAFAFA; }}
        h1 {{ font-size: 22px; font-weight: 600; }}
        h2 {{ font-size: 18px; font-weight: 600; margin: 32px 0 16px 0;
              border-bottom: 2px solid #E0E0E0; padding-bottom: 8px; }}
    </style>
</head>
<body>
    <header style="margin-bottom:32px;">
        <h1>Feedbackbericht</h1>
        <p style="color:#666; margin-top:4px;">
            {bericht.dateiname} &middot; {bericht.datum.strftime('%d.%m.%Y %H:%M')}
        </p>
    </header>

    <!-- Gesamtbewertung -->
    <div style="background:{gesamt_farbe}; color:{gesamt_text_farbe}; padding:24px;
                border-radius:12px; text-align:center; margin-bottom:24px;">
        <div style="font-size:14px; opacity:0.9;">Gesamtbewertung</div>
        <div style="font-size:42px; font-weight:700; margin:8px 0;">{gesamt_pkt}</div>
        <div style="font-size:18px; font-weight:500;">{gesamt_label}</div>
    </div>

    <!-- Heatmap -->
    <h2>Bewertungsübersicht</h2>
    <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(100px, 1fr));
                gap:8px; margin-bottom:24px;">
        {heatmap_cells}
    </div>

    <!-- Legende -->
    <div style="display:flex; gap:16px; justify-content:center; margin-bottom:32px; font-size:12px; color:#666;">
        <span><span style="display:inline-block;width:12px;height:12px;border-radius:2px;background:#2E7D32;vertical-align:middle;margin-right:4px;"></span>Sehr gut (85–100)</span>
        <span><span style="display:inline-block;width:12px;height:12px;border-radius:2px;background:#66BB6A;vertical-align:middle;margin-right:4px;"></span>Gut (70–84)</span>
        <span><span style="display:inline-block;width:12px;height:12px;border-radius:2px;background:#FFA726;vertical-align:middle;margin-right:4px;"></span>Genügend (50–69)</span>
        <span><span style="display:inline-block;width:12px;height:12px;border-radius:2px;background:#E53935;vertical-align:middle;margin-right:4px;"></span>Ungenügend (0–49)</span>
    </div>

    <!-- Prioritäten -->
    {"<h2>Wichtigste Verbesserungsvorschläge</h2><ol style='margin-bottom:24px; padding-left:24px; font-size:14px; line-height:1.8;'>" + prio_items + "</ol>" if prio_items else ""}

    <!-- Detailbewertung pro Kriterium -->
    <h2>Detailbewertung pro Kriterium</h2>
    {detail_rows}

    <footer style="margin-top:40px; padding-top:16px; border-top:1px solid #E0E0E0;
                   font-size:12px; color:#999; text-align:center;">
        Generiert durch das KI-Bewertungssystem &middot; BFH EPRP &middot; Cyril Schlup
    </footer>
</body>
</html>"""


def speichere_html_bericht(bericht: Feedbackbericht, pfad: Path | None = None) -> Path:
    """Speichert den HTML-Bericht als Datei."""
    if pfad is None:
        projekt_dir = Path(__file__).resolve().parent.parent
        pfad = (
            projekt_dir / "output"
            / f"feedback_{bericht.dateiname}_{bericht.datum.strftime('%Y%m%d_%H%M%S')}.html"
        )
    pfad.parent.mkdir(parents=True, exist_ok=True)
    html = generiere_html_bericht(bericht)
    pfad.write_text(html, encoding="utf-8")
    return pfad
