import os
import sys
import time
import threading

import requests

from pdf_lesen import lies_pdf, teile_text
from embeddings import erstelle_embedding, erstelle_embeddings, aehnlichkeit
from frage import ask_stream, ollama_erreichbar


def with_spinner(fn, *args, **kwargs):
    stop = threading.Event()

    def spinner():
        zeichen = "|/-\\"
        i = 0
        start = time.time()
        while not stop.is_set():
            sek = time.time() - start
            sys.stdout.write(f"\rDenkt nach {zeichen[i % 4]} ({sek:.0f}s)")
            sys.stdout.flush()
            i += 1
            time.sleep(0.1)

    t = threading.Thread(target=spinner, daemon=True)
    t.start()
    try:
        return fn(*args, **kwargs)
    finally:
        stop.set()
        t.join()
        sys.stdout.write("\r" + " " * 40 + "\r")
        sys.stdout.flush()


def waehle_aus(liste, frage_text):
    for nummer, eintrag in enumerate(liste, start=1):
        print(f"{nummer}: {eintrag}")

    while True:
        try:
            eingabe = int(input(frage_text))
        except ValueError:
            print("Bitte eine Zahl eingeben.")
            continue
        if eingabe in range(1, len(liste) + 1):
            return liste[eingabe - 1]
        print(f"Bitte eine Zahl von 1 bis {len(liste)} eingeben.")


# Fehler, bei denen Ollama nicht oder falsch antwortet
OLLAMA_FEHLER = (requests.exceptions.RequestException, RuntimeError)

# 0. Prüfen, ob Ollama läuft
if not ollama_erreichbar():
    print("Ollama ist nicht erreichbar. Starte Ollama und versuche es nochmal.")
    sys.exit(1)

# 1. Dokument auswählen, lesen und aufteilen
if not os.path.isdir("dokumente"):
    print('Der Ordner "dokumente" fehlt. Lege ihn an und kopiere PDFs hinein.')
    sys.exit(1)
pdfs = sorted([datei for datei in os.listdir("dokumente") if datei.lower().endswith(".pdf")])
if not pdfs:
    print('Im Ordner "dokumente" liegen keine PDFs.')
    sys.exit(1)

auswahl = waehle_aus(pdfs, "Welches Dokument? ")
text = lies_pdf("dokumente/" + auswahl)
if not text.strip():
    print(f'In "{auswahl}" wurde kein Text gefunden.')
    print("Wahrscheinlich ist es ein gescanntes PDF (nur Bilder). Dafür bräuchte es OCR.")
    sys.exit(1)
abschnitte = teile_text(text, 1000, 200)

# 2. Embeddings für alle Abschnitte in einem einzigen Request erstellen
print(f"Erstelle Embeddings für {len(abschnitte)} Abschnitte ...")
try:
    vektoren = with_spinner(erstelle_embeddings, abschnitte)
except OLLAMA_FEHLER as fehler:
    print(f"Embeddings konnten nicht erstellt werden: {fehler}")
    sys.exit(1)
print("Fertig.")

# Ab hier beliebig viele Fragen stellen, bis "exit" eingegeben wird
while True:
    # 3. Frage einlesen und umwandeln
    print()
    frage = input("Was willst du wissen? (exit zum Beenden) ").strip()
    if frage.lower() == "exit":
        break
    if not frage:
        continue
    try:
        frage_vektor = erstelle_embedding(frage)
    except OLLAMA_FEHLER as fehler:
        print(f"Fehler bei Ollama: {fehler}")
        continue

    # 4. Ähnlichkeit jedes Abschnitts zur Frage berechnen
    paare = []
    for abschnitt, vektor in zip(abschnitte, vektoren):
        wert = aehnlichkeit(frage_vektor, vektor)
        paare.append((wert, abschnitt))

    # 5. Nach Ähnlichkeit sortieren und die besten 3 ausgeben
    paare = sorted(paare, reverse=True)
    for wert, abschnitt in paare[:3]:
        print("=" * 60)
        print(f"Ähnlichkeit: {wert:.3f}")
        print(abschnitt)

    # 6. Die besten 3 Abschnitte zu einem Text verbinden
    beste = [abschnitt for wert, abschnitt in paare[:3]]
    kontext = "\n---\n".join(beste)

    # 7. Prompt bauen
    prompt = f"""Beantworte die Frage in erster Linie anhand der folgenden Abschnitte.
Wenn etwas nicht in den Abschnitten steht, darfst du dein allgemeines Wissen verwenden.
Kennzeichne dann aber klar, welche Aussagen aus den Abschnitten stammen
und welche aus deinem allgemeinen Wissen (diese können ungenau sein).

Abschnitte:
{kontext}

Frage: {frage}"""

    # 8. Antwort Wort für Wort ausgeben (Spinner nur bis das erste Stück kommt)
    print("=" * 60)
    print("ANTWORT:")
    try:
        teile = ask_stream("gemma3:12b", prompt)
        erstes = with_spinner(next, teile, "")
        print(erstes, end="", flush=True)
        for teil in teile:
            print(teil, end="", flush=True)
        print()
    except OLLAMA_FEHLER as fehler:
        print(f"\nFehler bei Ollama: {fehler}")
