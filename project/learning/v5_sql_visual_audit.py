"""Semantic checks of trusted SQL teaching visuals. Never execute learner submissions."""
import sqlite3
from collections import Counter
from .sql_mastery import SEED, WAREHOUSE_SEED

# One explicit concept/result check per individual visual, in addition to the
# independent database comparison below for visuals with calculated tables.
EXPECTATIONS = {
    "sql-s01": "Checkout → sales",
    "sql-s02": "Related tables and SQL",
    "sql-s03": "Application requests information",
    "sql-s04": "Remaining stock",
    "sql-s05": "Digital record",
    "sql-s06": "Selected column",
    "sql-s07": "Department primary key: 1",
    "sql-s08": "Enrolments (FK student_id, FK course_id)",
    "sql-s09": "Python, SQL",
    "sql-s10": "Repeated values avoided",
    "sql-s11": "CREATE ALTER DROP",
    "sql-s12": "Create a table",
    "sql-s13": "Insert",
    "sql-s14": "Start transaction",
    "sql-s15": "Exercise rules satisfied",
    "sql-s16": "Matching rows",
    "sql-s17": "Missing department",
    "sql-s18": "Product",
    "sql-s19": "Included",
    "sql-s20": "Stock descending",
    "sql-s21": "Both true → include",
    "sql-s22": "TRUE",
    "sql-s23": "5 samples",
    "sql-s24": "36000",
    "sql-s25": "75",
    "sql-s26": "Per product",
    "sql-s27": "Joined product",
    "sql-s28": "Joined rows",
    "sql-s29": "Products without departments",
    "sql-s30": "Ayanda",
    "sql-s31": "Match related records and combine columns",
    "sql-s32": "2588",
    "sql-s33": "Departments with products",
    "sql-s34": "TRIM",
    "sql-s35": "2027",
    "sql-s36": "Pass",
    "sql-s37": "Raw",
    "sql-s38": "Create view",
    "sql-s39": "Create temporary table",
    "sql-s40": "Group inventory value",
    "sql-s41": "Sequential",
    "sql-s42": "Idealised tree levels",
    "sql-s43": "Before index",
    "sql-s44": "Reveal correction",
    "sql-s45": "Pandas DataFrame",
    "sql-s46": "Group average retained on rows",
    "sql-s47": "Customers → Orders",
    "sql-s48": "R41,250",
    "sql-s49": "95",
    "sql-s50": "Join with a space",
    "sql-s51": "Product labels",
    "sql-s52": "Bound value:",
    "sql-s53": "Driver binds it to a placeholder",
    "sql-s54": "36000",
    "sql-s55": "Number of line items",
    "sql-s56": "Fact → Product",
    "sql-s57": "Star",
    "sql-s58": "Durban",
    "sql-s59": "Type 1 current city",
}
TABLE_VISUALS = {
    "sql-s05", "sql-s07", "sql-s16", "sql-s18", "sql-s24", "sql-s25",
    "sql-s27", "sql-s30", "sql-s32", "sql-s35", "sql-s48",
}

def memory_database():
    db = sqlite3.connect(":memory:", isolation_level=None)
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript(SEED)
    db.executescript(WAREHOUSE_SEED)
    return db

def cell(value):
    if value is None:
        return "NULL"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)

def audit_sql_visual(test, card, identity):
    result = card.locator(".sql-result")
    test.assertIn(EXPECTATIONS[identity], result.text_content(), identity)
    if identity not in TABLE_VISUALS:
        return
    # Exercise actual browser options against SQLite, rather than comparing one
    # JavaScript calculation to another. No production connections are used.
    fields = card.locator(".sql-controls select").all()
    original = [field.input_value() for field in fields]
    configurations = [None]
    for i, field in enumerate(fields):
        configurations.extend((i, option) for option in field.locator("option").evaluate_all(
            "els => els.map(e=>e.value)"))
    for config in configurations:
        for field, value in zip(fields, original):
            field.select_option(value)
        if config is not None:
            fields[config[0]].select_option(config[1])
        sql = result.locator("pre.sql-query").text_content()
        # Queries in this set are authored, read-only model queries. Restrict
        # to SELECT or WITH and run on a fresh disposable in-memory DB.
        test.assertTrue(sql.lstrip().upper().startswith(("SELECT ", "WITH ")), identity)
        db = memory_database()
        try:
            expected = [[cell(v) for v in row] for row in db.execute(sql)]
        finally:
            db.close()
        displayed = result.locator("table").last.locator("tbody tr").evaluate_all(
            "rows => rows.map(r=>[...r.querySelectorAll('td')].map(c=>c.textContent))")
        test.assertEqual(Counter(map(tuple, displayed)), Counter(map(tuple, expected)),
                         (identity, config, sql))
    for field, value in zip(fields, original):
        field.select_option(value)
