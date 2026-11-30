import psycopg

verbindung = psycopg.connect("postgresql://doku:doku@localhost:5432/doku")
cursor = verbindung.cursor()

cursor.execute("CREATE EXTENSION IF NOT EXISTS vector")
verbindung.commit()

cursor.execute("SELECT version()")
print(cursor.fetchone())

verbindung.close()
