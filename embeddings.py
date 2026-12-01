import requests
import math

# (Verbindungsaufbau, Warten auf Antwort) in Sekunden
TIMEOUT = (5, 600)


def _pruefe(daten):
    """Ollama meldet Fehler (z.B. Modell nicht installiert) im Feld "error"."""
    if "error" in daten:
        raise RuntimeError(f"Ollama-Fehler: {daten['error']}")
    return daten

def erstelle_embedding(text):
    antwort = requests.post(
        "http://localhost:11434/api/embed",
        json={
            "model": "bge-m3",
            "input": text,
        },
        timeout=TIMEOUT,
    )
    daten = _pruefe(antwort.json())
    return daten["embeddings"][0]


def erstelle_embeddings(texte):
    """Erstellt Embeddings für viele Texte mit einem einzigen Request."""
    antwort = requests.post(
        "http://localhost:11434/api/embed",
        json={
            "model": "bge-m3",
            "input": texte,
        },
        timeout=TIMEOUT,
    )
    daten = _pruefe(antwort.json())
    return daten["embeddings"]


def aehnlichkeit(a, b): 
    const = sum(x * y for x, y in zip(a, b)) 
    a_norm = math.sqrt(sum(i**2 for i in a))
    b_norm = math.sqrt(sum(i**2 for i in b))

    return const/(a_norm*b_norm)





if __name__ == "__main__":
    vektor = erstelle_embedding("Wie viel verdient eine Lehrperson?")
    print("Länge:", len(vektor))
    print(vektor[:5])

    v1 = erstelle_embedding("Wie viel verdient eine Lehrperson?")
    v2 = erstelle_embedding("Lohn einer Lehrerin im Kanton Luzern")
    v3 = erstelle_embedding("Rezept für Schokoladenkuchen")

    print("Lehrperson vs. Lohn:", aehnlichkeit(v1, v2))
    print("Lehrperson vs. Kuchen:", aehnlichkeit(v1, v3))