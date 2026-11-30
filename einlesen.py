import os

import psycopg
from pypdf import PdfReader

from pdf_lesen import teile_text
from embeddings import erstelle_embedding

DB_URL = "postgresql://doku:doku@localhost:5432/doku"


def erstelle_tabelle(verbindung):
    with verbindung.cursor() as cursor:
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


def ist_eingelesen(verbindung, dateiname):
    with verbindung.cursor() as cursor:
        cursor.execute("SELECT 1 FROM abschnitte WHERE datei = %s LIMIT 1", (dateiname,))
        return cursor.fetchone() is not None


def speichere_pdf(verbindung, dateiname, pfad):
    reader = PdfReader(pfad)
    anzahl = 0
    with verbindung.transaction():
        with verbindung.cursor() as cursor:
            for seitennummer, seite in enumerate(reader.pages, start=1):
                text = (seite.extract_text() or "").replace("\x00", "")
                for abschnitt in teile_text(text, 1000, 200):
                    if not abschnitt.strip():
                        continue
                    vektor = erstelle_embedding(abschnitt)
                    cursor.execute(
                        "INSERT INTO abschnitte (datei, seite, inhalt, embedding) "
                        "VALUES (%s, %s, %s, %s::vector)",
                        (dateiname, seitennummer, abschnitt, str(vektor)),
                    )
                    anzahl += 1
    return anzahl


def loesche_dokument(verbindung, dateiname):
    with verbindung.cursor() as cursor:
        cursor.execute("DELETE FROM abschnitte WHERE datei = %s", (dateiname,))
        return cursor.rowcount

if __name__ == "__main__":
    verbindung = psycopg.connect(DB_URL, autocommit=True)
    erstelle_tabelle(verbindung)

    pdfs = sorted([d for d in os.listdir("dokumente") if d.endswith(".pdf")])
    for datei in pdfs:
        if ist_eingelesen(verbindung, datei):
            print(f"{datei}: schon in der Datenbank, übersprungen")
            continue
        print(f"{datei}: wird eingelesen ...")
        anzahl = speichere_pdf(verbindung, datei, "dokumente/" + datei)
        print(f"{datei}: {anzahl} Abschnitte gespeichert")

    verbindung.close()
    print("Fertig.")