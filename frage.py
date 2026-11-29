# This is the beginning of this script 
import requests



def get_models():
    antwort = requests.get("http://localhost:11434/api/tags")
    daten = antwort.json()
    namen = []
    for modell in daten["models"]:
        namen.append(modell["name"])
    return namen

print(get_models())



def ask(model, frage):
    antwort = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": model,     # welches Modell antworten soll
            "prompt": frage,    # die Frage
            "stream": False,    # ganze Antwort auf einmal statt Wort für Wort
        },
    )
    daten = antwort.json()
    return daten["response"]


modelle = get_models()
print("Welches Modell willst du?")
auswahl = input()
print("Verwendetes Modell:", auswahl+1)

frage = input("Was ist deine Frage? ")
print(ask(auswahl, frage))