"""Trusted CI-only reference for parameter binding."""
def lookup_names(records, name, min_score):
    import sqlite3
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE person(id INT,name TEXT,score INT)")
        db.executemany("INSERT INTO person VALUES (?,?,?)",records)
        return [list(r) for r in db.execute("SELECT id,score FROM person WHERE name=? AND score>=? ORDER BY id",(name,min_score))]
