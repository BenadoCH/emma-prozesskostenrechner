# EMMA Prozesspotenzialanalyse - publikationsreife Webversion

Kompakter Streamlit-Rechner für `emma-solutions.ch`. Besucher erfassen einen Prozess, sehen Einspar- und Leistungspotenzial und laden die aktuelle Berechnung als gestalteten PDF-Report herunter. Es gibt keine Anmeldung und keine dauerhafte Speicherung der Eingaben.

## Standardwerte

- Prozessname: `Mein Prozess`
- Durchläufe pro Jahr: `10'000`
- Manueller Stundensatz: `CHF 60`
- Produktive EMMA-Verfügbarkeit: `70 %`
- EMMA-Zeitfaktor: `0.70`
- Prozessschritte: `Prozessschritt 1` bis `Prozessschritt 3`, jeweils `0.00` Minuten
- Jahreslizenz: `CHF 11'000` (feste Modellannahme)
- Einmalige Automatisierung: `CHF 5'000` (feste Modellannahme)

Der Button **Rechner zurücksetzen** stellt die editierbaren Standardwerte wieder her. Jahreslizenz und einmaliger Automatisierungsaufwand sind in der öffentlichen Version bewusst nicht editierbar.

## Lokaler Start

Voraussetzung: Python 3.11 oder neuer.

```bash
cd emma_prozesskosten_webtool_public
python3 -m venv .venv
source .venv/bin/activate          # macOS / Linux
# .venv\Scripts\activate         # Windows
pip install -r requirements.txt
streamlit run app.py
```

Danach ist die Anwendung normalerweise unter `http://localhost:8501` erreichbar.

## Veröffentlichung über Streamlit Community Cloud

1. Diesen Ordner in ein GitHub-Repository laden.
2. In Streamlit Community Cloud eine neue App aus diesem Repository erstellen.
3. Als Main file `app.py` angeben.
4. Nach dem Deployment die öffentliche Streamlit-Adresse testen.

Für eine öffentliche Version sollten im Repository keine Zugangsdaten, API-Keys oder Kundendaten enthalten sein. Dieser Rechner benötigt derzeit keine Secrets.

## Einbettung in Wix

In Wix eine eigene Seite, z.B. **Prozesspotenzial**, anlegen und dort ein HTML-/Embed-Element für eine externe Website einfügen. Als URL die veröffentlichte Streamlit-App verwenden. Für eine kompaktere Einbettung kann an die Streamlit-Adresse `?embed=true` angehängt werden.

Empfehlung für die Wix-Seite:

- Embed über die volle Content-Breite
- ausreichende Höhe, z.B. zunächst 1'600-2'000 px testen
- auf Mobilansicht separat prüfen
- Seitentitel und SEO-Text in Wix pflegen; der Rechner selbst bleibt auf die Interaktion fokussiert

## Berechnungslogik

- Manuelle Stunden p.a. = Minuten je Durchlauf / 60 × Durchläufe p.a.
- Manuelle Kosten p.a. = manuelle Stunden p.a. × manueller Stundensatz
- Produktive EMMA-Kapazität = 8'760 Stunden × produktive Verfügbarkeit
- EMMA-Zeitbedarf p.a. = manuelle Stunden p.a. × EMMA-Zeitfaktor
- EMMA-Kosten p.a. = EMMA-Zeitbedarf × (Jahreslizenz / produktive Kapazität)
- Kapazitätsverbrauch = EMMA-Zeitbedarf / produktive EMMA-Kapazität
- Einsparpotenzial p.a. = manuelle Kosten - anteilige EMMA-Kosten
- Ergebnis im ersten Jahr = manuelle Kosten - anteilige EMMA-Kosten - einmalige Automatisierung

Die Berechnung geht davon aus, dass die EMMA-Lizenz für mehrere Prozesse genutzt wird und bewertet deshalb nur den vom analysierten Prozess beanspruchten Anteil der produktiven Kapazität.

## Dateien

- `app.py` - Oberfläche
- `calculator.py` - Berechnungslogik
- `pdf_report.py` - PDF-Report
- `requirements.txt` - Abhängigkeiten
- `.streamlit/config.toml` - Theme
- `test_logic.py` - Plausibilitätstests
