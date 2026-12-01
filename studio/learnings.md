# Learnings

## 2026-12-01 — Short #1 „Der See ohne Grenze“

- **Netz:** Die Default-Umgebung erlaubt nur Paketregister. Eigene Umgebung `youtube-agent-skill` mit
  Hugging-Face-Hosts angelegt; `HF_HUB_DISABLE_XET=1` nötig.
- **Keine GPU:** Visuals per Code (Karten aus GSHHS-Daten). Rendern ~0,1 s/Frame, Short ≈ 3 min.
- **Faktencheck:** Positionen der Staaten zum Bodensee sind in Quellen widersprüchlich → nur
  formulieren, was mehrere Quellen übereinstimmend sagen; Primärquelle (swisstopo) bevorzugen.
- **Kartendaten können selbst falsch sein:** GSHHS/WDB zeichnet eine Grenze durch den Obersee, die
  rechtlich nicht existiert. Kartendaten nie ungeprüft als Wahrheit zeigen – und daraus wurde die Pointe.
- **Visuelle QA hat 3 echte Fehler gefunden**, die `qa.py` nicht sieht: Untersee-Markierung lief in den
  Überlinger See, Länderschilder überlagerten Untertitel, Grenzlinie zu dünn. → Immer Kontaktbogen ansehen.
- **Aussprache-QA:** Wörter, die isoliert sauber sind, können im Fließtext kippen („wem“, „Anrainer“).
  Rückprüfung am fertigen Video ist Pflicht; Umformulieren ist die schnellste Lösung.

## Offene Experimente

- Hook-Variante „Wo ist das?“ (Zoom ohne Text) vs. Frage-Text sofort – sobald echte Daten da sind.

- **Korrekturen können neue Fehler einführen:** „die Anrainer“ → „die drei Staaten“ hätte die Aussprache
  verbessert, war aber sachlich falsch (in der Fischerei-Konferenz sitzt auch Liechtenstein). Jede
  Umformulierung erneut gegen `research.md` prüfen.
