import psycopg
import streamlit as st

from embeddings import erstelle_embedding
from frage import ask

DB_URL = "postgresql://doku:doku@localhost:5432/doku"
MODELL = "gemma4:26b"
ANZAHL_TREFFER = 8
VERLAUF_LAENGE = 6  # wie viele frühere Nachrichten das Modell mitbekommt


@st.cache_resource
def verbinde():
    return psycopg.connect(DB_URL, autocommit=True)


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

if "nachrichten" not in st.session_state:
    st.session_state.nachrichten = []

# Bisherige Nachrichten anzeigen
for n in st.session_state.nachrichten:
    with st.chat_message(n["rolle"]):
        st.markdown(n["text"])
        if n.get("quellen"):
            with st.expander("Quellen"):
                for q in n["quellen"]:
                    st.write(q)

# Neue Frage
frage = st.chat_input("Frag etwas zu deinen Dokumenten")

if frage:
    verlauf = st.session_state.nachrichten[-VERLAUF_LAENGE:]
    st.session_state.nachrichten.append({"rolle": "user", "text": frage})
    with st.chat_message("user"):
        st.markdown(frage)

    # Für die Suche die vorherige Frage mitnehmen, damit Nachfragen funktionieren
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