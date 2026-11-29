import requests


def erstelle_embedding(text):
    antwort = requests.post(
        "http://localhost:11434/api/embed",
        json={
            "model": "bge-m3",
            "input": text,
        },
    )
    daten = antwort.json()
    return daten["embeddings"][0]


# Test
vektor = erstelle_embedding("Wie viel verdient eine Lehrperson?")
print("Länge:", len(vektor))
print(vektor[:5])