"""Additive SQL lessons, with isolated browser execution and no official grade writes."""
import json
from functools import lru_cache
from pathlib import Path
from django.http import Http404
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe, require_http_methods
from users.access import learning_access
from .foundation_views import scoped
from .python_views import studio_response
from .df_professional import render_notes

ROOT = Path(__file__).with_name("professional_content")
SEED = """CREATE TABLE IF NOT EXISTS departments(id INTEGER PRIMARY KEY,department_name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS products(product_id INTEGER PRIMARY KEY,product_name TEXT NOT NULL,price REAL NOT NULL CHECK(price>=0),stock INTEGER NOT NULL CHECK(typeof(stock)='integer' AND stock>=0),department_id INTEGER REFERENCES departments(id));
INSERT OR IGNORE INTO departments VALUES(1,'Computing'),(2,'Accessories'),(3,'Science'),(4,'Books');
INSERT OR IGNORE INTO products VALUES(101,'Laptop',12000,3,1),(102,'Mouse',180,30,2),(103,'Keyboard',450,12,2),(104,'Thermometer',250,8,3),(105,'Notebook',60,0,NULL);
CREATE TABLE IF NOT EXISTS python_class(student_name TEXT PRIMARY KEY);
INSERT OR IGNORE INTO python_class VALUES('Ayanda'),('Sam'),('Lerato');
CREATE TABLE IF NOT EXISTS sql_class(student_name TEXT PRIMARY KEY);
INSERT OR IGNORE INTO sql_class VALUES('Sam'),('Nandi'),('Mika');
CREATE TABLE IF NOT EXISTS participants(id INTEGER PRIMARY KEY,department TEXT);
INSERT OR IGNORE INTO participants VALUES(1,' DATA SCIENCE '),(2,'data science'),(3,'DataScience'),(4,' Cloud ');
CREATE TABLE IF NOT EXISTS sales(id INTEGER PRIMARY KEY,department TEXT,revenue REAL);
INSERT OR IGNORE INTO sales VALUES(1,'Computing',12000),(2,'Computing',24000),(3,'Accessories',1800),(4,'Accessories',2700),(5,'Science',750);
CREATE TABLE IF NOT EXISTS measurements(id INTEGER PRIMARY KEY,batch_id INTEGER,reading REAL);
WITH RECURSIVE numbers(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM numbers WHERE n<10000)
INSERT OR IGNORE INTO measurements SELECT n,n%100,20+(n%50)/10.0 FROM numbers;
CREATE TABLE IF NOT EXISTS lab_readings(id INTEGER PRIMARY KEY,concentration REAL);
INSERT OR IGNORE INTO lab_readings VALUES(1,12),(2,14),(3,13),(4,11),(5,15);
CREATE TABLE IF NOT EXISTS warehouses(id INTEGER PRIMARY KEY,stock INTEGER NOT NULL CHECK(typeof(stock)='integer' AND stock>=0));
INSERT OR IGNORE INTO warehouses VALUES(1,20),(2,10);
"""

WAREHOUSE_SEED = """CREATE TABLE IF NOT EXISTS dw_dim_product(product_key INTEGER PRIMARY KEY,product_name TEXT NOT NULL,category TEXT NOT NULL);
INSERT OR IGNORE INTO dw_dim_product VALUES(1,'Mouse','Accessories'),(2,'Keyboard','Accessories'),(3,'Thermometer','Science');
CREATE TABLE IF NOT EXISTS dw_dim_store(store_key INTEGER PRIMARY KEY,city TEXT NOT NULL);
INSERT OR IGNORE INTO dw_dim_store VALUES(1,'Durban'),(2,'Pretoria');
CREATE TABLE IF NOT EXISTS dw_dim_date(date_key INTEGER PRIMARY KEY,calendar_date TEXT NOT NULL,month TEXT NOT NULL);
INSERT OR IGNORE INTO dw_dim_date VALUES(20270115,'2027-01-15','2027-01'),(20270701,'2027-07-01','2027-07');
CREATE TABLE IF NOT EXISTS dw_fact_sales(sale_id INTEGER PRIMARY KEY,product_key INTEGER NOT NULL REFERENCES dw_dim_product(product_key),store_key INTEGER NOT NULL REFERENCES dw_dim_store(store_key),date_key INTEGER NOT NULL REFERENCES dw_dim_date(date_key),quantity INTEGER NOT NULL,unit_price_cents INTEGER NOT NULL);
INSERT OR IGNORE INTO dw_fact_sales VALUES(1,1,1,20270115,2,18000),(2,2,1,20270115,1,45000),(3,3,2,20270701,3,25000),(4,1,2,20270701,1,18000);
CREATE TABLE IF NOT EXISTS dw_category(category_key INTEGER PRIMARY KEY,category TEXT UNIQUE NOT NULL);
INSERT OR IGNORE INTO dw_category VALUES(1,'Accessories'),(2,'Science');
CREATE TABLE IF NOT EXISTS dw_snow_product(product_key INTEGER PRIMARY KEY,product_name TEXT NOT NULL,category_key INTEGER NOT NULL REFERENCES dw_category(category_key));
INSERT OR IGNORE INTO dw_snow_product VALUES(1,'Mouse',1),(2,'Keyboard',1),(3,'Thermometer',2);
CREATE TABLE IF NOT EXISTS dw_customer_history(customer_key INTEGER PRIMARY KEY,customer_id TEXT NOT NULL,city TEXT NOT NULL,valid_from TEXT NOT NULL,valid_to TEXT,CHECK(valid_to IS NULL OR valid_from<valid_to),UNIQUE(customer_id,valid_from));
CREATE UNIQUE INDEX IF NOT EXISTS dw_one_current_customer ON dw_customer_history(customer_id) WHERE valid_to IS NULL;
INSERT OR IGNORE INTO dw_customer_history VALUES(1,'C001','Durban','2027-01-01','2027-07-01'),(2,'C001','Pretoria','2027-07-01',NULL);
CREATE TABLE IF NOT EXISTS dw_customer_sales(sale_id INTEGER PRIMARY KEY,customer_key INTEGER NOT NULL REFERENCES dw_customer_history(customer_key),sale_date TEXT NOT NULL,revenue_cents INTEGER NOT NULL);
INSERT OR IGNORE INTO dw_customer_sales VALUES(1,1,'2027-01-15',36000),(2,2,'2027-07-01',75000);
"""

@lru_cache(maxsize=1)
def lessons():
    data = json.loads((ROOT / "sql_mastery.json").read_text(encoding="utf-8"))
    assert [row["id"] for row in data] == [f"sql-{i:02}" for i in range(1,17)]
    return data

def lesson_links():
    return [{"key": row["id"], "title": row["number"] + " — " + row["title"],
             "url": reverse("learning:sql_lesson", args=[row["id"]])} for row in lessons()]

@learning_access
@never_cache
@require_safe
def lesson(request, key):
    scoped(request)
    item = next((row for row in lessons() if row["id"] == key), None)
    if not item:
        raise Http404
    from .roadmap import foundation_modules
    from .course_contents import course_contents
    from .foundation_expanded import module_zero_links
    nav = lesson_links()
    index = lessons().index(item)
    from .curriculum_v5 import depth_note
    return studio_response(request, "sql_mastery.html", {
        "v5_depth": depth_note(key),
        "key": "df001", "lesson": item, "notes": render_notes(item["notes"]),
        "sql_navigation": nav, "previous": nav[index-1] if index else None,
        "following": nav[index+1] if index+1<len(nav) else None,
        "unified_course_contents": course_contents(foundation_modules(request.user, True), module_zero_links(), "df001"),
        "language": "sql", "studio_id": "engineering-runner", "studio_cases_id": "sql-lesson-cases",
        "python_target": "sql-code", "cases": [], "seed": SEED,
        "warehouse_seed": WAREHOUSE_SEED if key in {"sql-02","sql-03","sql-16"} else "",
    })


SQL_LAB_SOURCE = "BIH SQL formative laboratories"

@lru_cache(maxsize=1)
def lab_catalogue():
    import hashlib
    raw = (ROOT / "sql_labs.json").read_bytes()
    # Separate content-addressed pack: never change the original DF001 revision.
    rows = json.loads(raw)
    assert [r["id"] for r in rows] == [f"sql-l{i:02}" for i in range(4,21)]
    return hashlib.sha256(raw).hexdigest(), rows

@lru_cache(maxsize=1)
def alignment_catalogue():
    import hashlib
    raw = (ROOT / "sql_alignment_labs.json").read_bytes()
    rows = json.loads(raw)
    assert [r["id"] for r in rows] == [f"sql-l{i:02}" for i in range(21,26)]
    return hashlib.sha256(raw).hexdigest(), rows

ALIGNMENT_SOURCE = "BIH SQL alignment laboratories"

def lab_links(user=None):
    from v4learning.models import LabDraft
    statuses = {}
    if user is not None:
        for source, (revision, rows) in ((SQL_LAB_SOURCE, lab_catalogue()), (ALIGNMENT_SOURCE, alignment_catalogue())):
            allowed = {row["id"] for row in rows}
            for draft in LabDraft.objects.filter(user=user, pack__revision=revision, pack__source=source, pack__approved=True):
                if draft.laboratory in allowed:
                    statuses[draft.laboratory] = "Self-complete" if draft.completed else "Draft saved"
    return [{"id": row["id"], "title": row["title"],
             "url": reverse("learning:sql_lab", args=[row["id"]]), "status": statuses.get(row["id"], "Not started")}
            for row in [*lab_catalogue()[1], *alignment_catalogue()[1]]]

LEGACY_PRACTICE = {
    "df001-l01": ["Design the student/results schema and identify its keys.",
                  "Implement the existing function and run its tests.",
                  "Try an invalid foreign key and explain the error.",
                  "Draw an ERD and explain the relationship to a university registration system."],
    "df001-l02": ["Inspect a small fictional set of student marks.",
                  "Implement the existing threshold query and check the expected rows.",
                  "Compare WHERE and HAVING, and explain the empty-result behaviour.",
                  "Join fictional student and result tables; summarise marks by subject."],
    "df001-l03": ["Create a synthetic product DataFrame with pandas.",
                  "Implement the original SQLite integration task and run its tests.",
                  "Test empty input and verify field names and data types.",
                  "Use SQL aggregation and pandas to prepare an inventory report."],
}

@learning_access
@never_cache
@require_http_methods(["GET", "POST"])
def laboratory(request, key):
    from django.http import HttpResponseBadRequest
    from django.shortcuts import redirect
    from django.db import transaction
    from v4learning.models import PracticePack, LabDraft
    scoped(request)
    revision, rows = lab_catalogue()
    source = SQL_LAB_SOURCE
    if key in {row["id"] for row in alignment_catalogue()[1]}:
        revision, rows = alignment_catalogue()
        source = ALIGNMENT_SOURCE
    selected = next((row for row in rows if row["id"] == key), None)
    if not selected:
        raise Http404
    pack = PracticePack.objects.filter(revision=revision, source=source, approved=True).first()
    if request.method == "POST":
        action, code, reflection = (request.POST.get(k, "") for k in ("action","code","reflection"))
        if request.POST.get("revision") != revision or action not in {"save","complete"} or len(code)>8000 or len(reflection)>1500:
            return HttpResponseBadRequest("Invalid laboratory action or revision.")
        if action == "complete" and (not code.strip() or not reflection.strip()):
            return HttpResponseBadRequest("Include SQL and your investigation notes.")
        saved = json.dumps({"code":code,"reflection":reflection}, ensure_ascii=False)
        if len(saved)>16000:
            return HttpResponseBadRequest("Saved work exceeds the storage limit.")
        with transaction.atomic():
            pack, _ = PracticePack.objects.get_or_create(revision=revision, defaults={
                "source":source, "approved":True,
                "content":{"laboratories":[{k:v for k,v in row.items() if k!="reference"} for row in rows]}})
            if pack.source != source or not pack.approved:
                return HttpResponseBadRequest("Laboratory pack unavailable.")
            LabDraft.objects.update_or_create(pack=pack,user=request.user,laboratory=key,
                 defaults={"code":saved,"completed":action=="complete"})
        return redirect("learning:sql_lab",key=key)
    draft = LabDraft.objects.filter(pack=pack,user=request.user,laboratory=key).first() if pack else None
    saved = json.loads(draft.code) if draft else {}
    from .curriculum_v5 import professional_lab_review, executable_sql_contracts
    return studio_response(request,"sql_lab.html",{
        "v5_proposed_lab": professional_lab_review(key) if request.user.is_superuser else None,
        "v5_executable_lab": executable_sql_contracts().get(key) if request.user.is_superuser and request.GET.get("v5_preview") == "1" else None,
        "lab":{k:v for k,v in selected.items() if k!="reference"}, "revision":revision,
        "code":saved.get("code",selected["starter"]),"reflection":saved.get("reflection",""),
        "draft":draft,"language":selected.get("language","sql"),"studio_id":"engineering-runner",
        "studio_cases_id":"sql-lab-cases","python_target":"sql-code",
        "cases":selected["cases"] if selected.get("language")=="python" else [{**case,"setup":WAREHOUSE_SEED if selected.get("warehouse") else SEED} for case in selected["cases"]],
        "seed":WAREHOUSE_SEED if selected.get("warehouse") else SEED,
        "sql_lab_navigation":lab_links(),
    })
