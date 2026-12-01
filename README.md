# 📄 Doku-Assistent

Ein lokaler Dokumenten-Assistent (RAG): PDFs hochladen und Fragen dazu stellen. Die Antworten enthalten Quellenangaben (Datei und Seite).
Alles läuft lokal, es werden keine Daten an externe Dienste geschickt.

## Funktionsweise

1. **Einlesen:** Der Text der PDFs wird mit `pypdf` gelesen und in Abschnitte von 1000 Zeichen mit 200 Zeichen Überlappung geteilt.
2. **Embeddings:** Für jeden Abschnitt wird mit `bge-m3` (über Ollama) ein Vektor erstellt.
3. **Speichern:** Die Vektoren landen in PostgreSQL mit der Erweiterung `pgvector`.
4. **Suchen:** Die Frage wird ebenfalls in einen Vektor umgewandelt. Die ähnlichsten Abschnitte werden über die Kosinus-Distanz gefunden.
5. **Antworten:** Ein lokales Sprachmodell (Ollama) beantwortet die Frage nur anhand dieser Abschnitte und nennt die Quellen.

## Technik

- Python, Streamlit (Weboberfläche)
- Ollama (Sprachmodell und Embeddings mit `bge-m3`)
- PostgreSQL 17 mit pgvector (Docker)

## Starten

Voraussetzungen: Python 3, Docker und [Ollama](https://ollama.com).

```bash
# Modelle laden
ollama pull bge-m3
ollama pull gemma4:26b      # oder ein anderes Modell, siehe MODELL in app.py

# Datenbank starten
docker compose up -d

# Python-Umgebung
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# App starten
streamlit run app.py
```

Danach öffnet sich die App im Browser. PDFs kannst du in der Seitenleiste hochladen.

> Hinweis: Die Zugangsdaten in `compose.yaml` (`doku`/`doku`) sind nur für die lokale Entwicklung gedacht.

## Dateien

| Datei | Zweck |
|---|---|
| `app.py` | Weboberfläche: Upload, Löschen, Chat mit Gesprächsverlauf |
| `einlesen.py` | Tabelle anlegen, PDFs in die Datenbank einlesen |
| `embeddings.py` | Embeddings über Ollama, Kosinus-Ähnlichkeit |
| `pdf_lesen.py` | PDF-Text lesen und in Abschnitte teilen |
| `frage.py` | Anfrage an das Sprachmodell |
| `suche.py`, `suche_db.py` | Frühere Kommandozeilen-Versionen der Suche |
| `test_db.py` | Verbindungstest zur Datenbank |
