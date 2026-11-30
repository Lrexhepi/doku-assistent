import psycopg

from embeddings import erstelle_embedding
from frage import ask

DB_URL = "postgresql://doku:doku@localhost:5432/doku"
MODELL = "gemma3:12b"
ANZAHL_TREFFER = 5
verbindung = psycopg.connect(DB_URL)
cursor = verbindung.cursor()

while True:
    frage = input("\nWas willst du wissen? (exit zum Beenden) ")
    if frage.lower() == "exit":
        break

    # 1. Frage in einen Vektor umwandeln
    frage_vektor = str(erstelle_embedding(frage))

    # 2. Die Datenbank sucht die ähnlichsten Abschnitte aus ALLEN PDFs
    cursor.execute(
        """
        SELECT datei, seite, inhalt, 1 - (embedding <=> %s::vector) AS aehnlichkeit
        FROM abschnitte
        ORDER BY embedding <=> %s::vector
        LIMIT %s
        """,
        (frage_vektor, frage_vektor, ANZAHL_TREFFER),
    )
    treffer = cursor.fetchall()

    # 3. Gefundene Quellen anzeigen
    print("\nGefundene Quellen:")
    for datei, seite, inhalt, wert in treffer:
        print(f"  {wert:.3f}  {datei}, Seite {seite}")

    # 4. Kontext mit Quellenangabe bauen
    kontext = "\n---\n".join(
        f"[Quelle: {datei}, Seite {seite}]\n{inhalt}"
        for datei, seite, inhalt, wert in treffer
    )

    prompt = f"""Beantworte die Frage nur anhand der folgenden Abschnitte.
Wenn die Antwort nicht darin steht, sag das ehrlich.
Wenn die Abschnitte die Frage nur teilweise beantworten, sag genau, was fehlt.
Gib bei jeder Aussage die Quelle in eckigen Klammern an, z. B. [Datei, Seite 3].

Abschnitte:
{kontext}

Frage: {frage}"""

    # 5. Antwort holen
    print("\nANTWORT:")
    print(ask(MODELL, prompt))

verbindung.close()