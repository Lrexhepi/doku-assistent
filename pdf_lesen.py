from pypdf import PdfReader 

def lies_pdf(pfad): 
    reader = PdfReader(pfad)
    text = ""
    for seite in reader.pages:
        text += seite.extract_text() + "\n"

    return text 


text = lies_pdf("dokumente/75-24-1.de.pdf")
print(text[:500])
print("Anzahl Zeichen:", len(text))