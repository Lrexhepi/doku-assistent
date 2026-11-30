import os

import psycopg
from pypdf import PdfReader

from pdf_lesen import teile_text
from embeddings import erstelle_embedding

DB_URL = "postgresql://doku:doku@localhost:5432/doku"

# 1. Verbindung öffnen und Tabelle anlegen (falls noch nicht vorhanden)
verbindung = psycopg.connect(DB_URL)
cursor = verbindung.cursor()
cursor.execute("CREATE EXTENSION IF NOT EXISTS vector")
cursor.execute("""
    CREATE TABLE IF NOT EXISTS abschnitte (
        id        SERIAL PRIMARY KEY,
        datei     TEXT NOT NULL,
        seite     INTEGER NOT NULL,
        inhalt    TEXT NOT NULL,
        embedding vector(1024)
    )
""")
verbindung.commit()

# 2. Alle PDFs im Ordner durchgehen
pdfs = sorted([d for d in os.listdir("dokumente") if d.endswith(".pdf")])

for datei in pdfs:
    # Schon eingelesen? Dann überspringen
    cursor.execute("SELECT 1 FROM abschnitte WHERE datei = %s LIMIT 1", (datei,))
    if cursor.fetchone():
        print(f"{datei}: schon in der Datenbank, übersprungen")
        continue

    print(f"{datei}: wird eingelesen ...")
    reader = PdfReader("dokumente/" + datei)
    anzahl = 0

    # 3. Seite für Seite lesen und aufteilen
    for seitennummer, seite in enumerate(reader.pages, start=1):
        text = (seite.extract_text() or "").replace("\x00", "")

        for abschnitt in teile_text(text, 1000, 200):
            if not abschnitt.strip():
                continue
            vektor = erstelle_embedding(abschnitt)
            cursor.execute(
                "INSERT INTO abschnitte (datei, seite, inhalt, embedding) "
                "VALUES (%s, %s, %s, %s::vector)",
                (datei, seitennummer, abschnitt, str(vektor)),
            )
            anzahl += 1

    verbindung.commit()
    print(f"{datei}: {anzahl} Abschnitte gespeichert")

verbindung.close()
print("Fertig.")