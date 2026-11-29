# This is the beginning of this script 
import requests


def get_models():
    antwort = requests.get("http://localhost:11434/api/tags")
    daten = antwort.json()
    namen = []
    for modell in daten["models"]:
        name = modell["name"]
        if "bge" not in name:
            namen.append(name)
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
for nummer, name in enumerate(modelle, start=1):
    print(f"{nummer}: {name}")

# So lange fragen, bis die Eingabe gültig ist
while True:
    try:
        eingabe = int(input("Welches Modell? "))
    except ValueError:
        print("Bitte eine Zahl eingeben.")
        continue

    if eingabe in range(1, len(modelle) + 1):
        break

    print(f"Bitte eine Zahl von 1 bis {len(modelle)} eingeben.")

auswahl = modelle[eingabe - 1]
print("Verwendetes Modell:", auswahl)

Exit = True 
while Exit == True: 
    frage = input("Was ist deine Frage? ")
    print(ask(auswahl, frage))

    if frage == "exit": 
        break

