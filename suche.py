import os

from pdf_lesen import lies_pdf, teile_text
from embeddings import erstelle_embedding, aehnlichkeit
from frage import ask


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


# 1. Dokument auswählen, lesen und aufteilen
pdfs = sorted([datei for datei in os.listdir("dokumente") if datei.endswith(".pdf")])
auswahl = waehle_aus(pdfs, "Welches Dokument? ")
text = lies_pdf("dokumente/" + auswahl)
abschnitte = teile_text(text, 1000, 200)

# 2. Für jeden Abschnitt ein Embedding erstellen
print(f"Erstelle Embeddings für {len(abschnitte)} Abschnitte ...")
vektoren = []
for abschnitt in abschnitte:
    vektoren.append(erstelle_embedding(abschnitt))
print("Fertig.")

# 3. Frage einlesen und umwandeln
frage = input("Was willst du wissen? ")
frage_vektor = erstelle_embedding(frage)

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
prompt = f"""Beantworte die Frage nur anhand der folgenden Abschnitte.
Wenn die Antwort nicht darin steht, sag das ehrlich.

Abschnitte:
{kontext}

Frage: {frage}"""

# 8. Antwort vom Modell holen
print("=" * 60)
print("ANTWORT:")
print(ask("gemma3:12b", prompt))