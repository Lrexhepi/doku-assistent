from pypdf import PdfReader 

def lies_pdf(pfad): 
    reader = PdfReader(pfad)
    text = ""
    for seite in reader.pages:
        text += seite.extract_text() + "\n"

    return text 

def teile_text(text, groesse): 
    free_liste = []
    for i in range(0, len(text), groesse): 
        free_liste.append(text[i: i+ groesse])

    return free_liste


text = lies_pdf("dokumente/75-24-1.de.pdf")
print("Anzahl Zeichen:", len(text))

abschnitte = teile_text(text, 1000)
print("Anzahl Abschnitte:", len(abschnitte))
print(abschnitte[0])
print("-----")
print(abschnitte[1])