from pdf_lesen import lies_pdf, teile_text
from embeddings import erstelle_embedding, aehnlichkeit

# 1. PDF lesen und aufteilen
text = lies_pdf("dokumente/75-24-1.de.pdf")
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