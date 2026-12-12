"""BILM: exact allowlisted visual IDs, no source HTML, code or arbitrary parameters."""
from django.template.loader import render_to_string

NAMES = {
    "course-roadmap", "weighted-score", "numpy-array", "project-heatmap",
    "participant-table", "cleaning-workflow", "cleaning-log", "database-relations",
    "chart-selection", "eda-scatter", "assessment-rubric", "lesson-completion",
}
COURSE = ["Python fundamentals","NumPy","Pandas","Data cleaning","Tables and joins","Visualization","EDA","Validation","Foundation project"]
SCORES = [[78,82,75,80],[91,88,84,90],[65,71,69,74],[84,79,88,86],[58,64,61,67]]
PARTICIPANTS = [
    [1,"Ayanda","Data Science","Beginner","2026-01-05","ayanda",2,80],
    [2,"Lerato","Networking","Beginner","2026-02-01","",1,65],
    [3,"Sam","data science","Junior","2026-02-10","sam",3,90],
    [4,"Thabo","Cloud","Beginner","invalid","thabo",0,105],
    [5,"Nandi","Networking","Junior","2026-03-01","nandi",4,95],
    [5,"Nandi","Networking","Junior","2026-03-01","nandi",4,95],
    [6,"Mika","DataScience","Beginner","2026-03-12","mika","unknown",""],
]
FIELDS = ["participant_id","name","team","experience_level","join_date","github_username","projects_completed","attendance_rate"]

def render_bilm(name):
    if name not in NAMES:
        return None
    return render_to_string("bilm/visual.html", {
        "name":name,"course":COURSE,"scores":SCORES,"participants":PARTICIPANTS,"fields":FIELDS,
        "weights":[("Technical feasibility",40,80),("Market potential",30,70),("Impact",20,90),("Presentation",10,60)],
        "cleaning":["Detect","Document","Decide","Transform","Validate"],
        "log_fields":[("Problem","Inconsistent team names"),("Evidence","data science, DataScience"),("Decision","Standardize known aliases"),("Transformation","Normalize text"),("Validation","Check allowed categories")],
        "points":[(a,p,42+int(a*2.8),190-p*34) for a,p in [(80,2),(65,1),(90,3),(95,4)]],
    })
