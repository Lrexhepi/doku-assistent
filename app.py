import os

import psycopg
import streamlit as st

from embeddings import erstelle_embedding
from frage import ask
from einlesen import erstelle_tabelle, ist_eingelesen, speichere_pdf, loesche_dokument

DB_URL = "postgresql://doku:doku@localhost:5432/doku"
MODELL = "gemma4:26b"
ANZAHL_TREFFER = 8
VERLAUF_LAENGE = 6
ORDNER = "dokumente"


@st.cache_resource
def verbinde():
    verbindung = psycopg.connect(DB_URL, autocommit=True)
    erstelle_tabelle(verbindung)
    return verbindung


def suche(text):
    vektor = str(erstelle_embedding(text))
    with verbinde().cursor() as cursor:
        cursor.execute(
            """
            SELECT datei, seite, inhalt, 1 - (embedding <=> %s::vector)
            FROM abschnitte
            ORDER BY embedding <=> %s::vector
            LIMIT %s
            """,
            (vektor, vektor, ANZAHL_TREFFER),
        )
        return cursor.fetchall()


def liste_dokumente():
    with verbinde().cursor() as cursor:
        cursor.execute("SELECT datei, COUNT(*) FROM abschnitte GROUP BY datei ORDER BY datei")
        return cursor.fetchall()


def baue_prompt(frage, treffer, verlauf):
    kontext = "\n---\n".join(
        f"[Quelle: {datei}, Seite {seite}]\n{inhalt}"
        for datei, seite, inhalt, wert in treffer
    )
    verlauf_text = "\n".join(
        f"{'Benutzer' if n['rolle'] == 'user' else 'Assistent'}: {n['text']}"
        for n in verlauf
    )
    return f"""Du bist ein Assistent, der Fragen zu Dokumenten beantwortet.
Beantworte die Frage nur anhand der folgenden Abschnitte.
Wenn die Antwort nicht darin steht, sag das ehrlich.
Wenn die Abschnitte die Frage nur teilweise beantworten, sag genau, was fehlt.
Gib bei jeder Aussage die Quelle in eckigen Klammern an, z. B. [Datei, Seite 3].
Berücksichtige den bisherigen Gesprächsverlauf, um Nachfragen zu verstehen.

Bisheriger Gesprächsverlauf:
{verlauf_text}

Abschnitte:
{kontext}

Aktuelle Frage: {frage}"""


# ---------- Oberfläche ----------

st.set_page_config(page_title="Doku-Assistent", page_icon="📄")
st.title("📄 Doku-Assistent")

# ---------- Seitenleiste: Dokumente ----------

with st.sidebar:
    st.header("📂 Dokumente")

    hochgeladen = st.file_uploader(
        "PDFs hinzufügen", type="pdf", accept_multiple_files=True
    )

    if hochgeladen and st.button("Einlesen"):
        os.makedirs(ORDNER, exist_ok=True)
        for datei in hochgeladen:
            name = os.path.basename(datei.name)

            if ist_eingelesen(verbinde(), name):
                st.info(f"{name} ist schon vorhanden.")
                continue

            pfad = os.path.join(ORDNER, name)
            with open(pfad, "wb") as f:
                f.write(datei.getbuffer())

            with st.spinner(f"{name} wird eingelesen ..."):
                anzahl = speichere_pdf(verbinde(), name, pfad)
            st.success(f"{name}: {anzahl} Abschnitte gespeichert")

    st.subheader("In der Datenbank")
    for datei, anzahl in liste_dokumente():
        spalte_name, spalte_knopf = st.columns([4, 1])
        spalte_name.write(f"{datei} ({anzahl})")

        if spalte_knopf.button("🗑️", key=f"loeschen_{datei}", help="Dokument löschen"):
            loesche_dokument(verbinde(), datei)
            pfad = os.path.join(ORDNER, os.path.basename(datei))
            if os.path.exists(pfad):
                os.remove(pfad)
            st.rerun()

# ---------- Chat ----------

if "nachrichten" not in st.session_state:
    st.session_state.nachrichten = []

for n in st.session_state.nachrichten:
    with st.chat_message(n["rolle"]):
        st.markdown(n["text"])
        if n.get("quellen"):
            with st.expander("Quellen"):
                for q in n["quellen"]:
                    st.write(q)

frage = st.chat_input("Frag etwas zu deinen Dokumenten")

if frage:
    verlauf = st.session_state.nachrichten[-VERLAUF_LAENGE:]
    st.session_state.nachrichten.append({"rolle": "user", "text": frage})
    with st.chat_message("user"):
        st.markdown(frage)

    fruehere_fragen = [n["text"] for n in verlauf if n["rolle"] == "user"]
    suchtext = fruehere_fragen[-1] + " " + frage if fruehere_fragen else frage

    with st.chat_message("assistant"):
        with st.spinner("Suche in deinen Dokumenten ..."):
            treffer = suche(suchtext)
            antwort = ask(MODELL, baue_prompt(frage, treffer, verlauf))
        st.markdown(antwort)
        quellen = [f"{wert:.3f} · {datei}, Seite {seite}" for datei, seite, inhalt, wert in treffer]
        with st.expander("Quellen"):
            for q in quellen:
                st.write(q)

    st.session_state.nachrichten.append(
        {"rolle": "assistant", "text": antwort, "quellen": quellen}
    )