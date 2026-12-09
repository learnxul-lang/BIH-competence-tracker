"""Engineering tools registry. Native tools never execute on the Django host."""
from django.http import Http404
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from .python_views import runtime_access, studio_response

TOOLS = {
    "python": ("Python", "Data, scripting and research", True),
    "javascript": ("JavaScript", "Browser JavaScript", True),
    "typescript": ("TypeScript", "Single-file transpilation and execution", True),
    "html": ("HTML", "Static document preview", True),
    "css": ("CSS", "Stylesheet preview", True),
    "sql": ("SQLite", "In-memory practice database", True),
    "json": ("JSON", "Syntax validation", True),
    "yaml": ("YAML", "Safe syntax validation", True),
    "network": ("Network topology", "Graph reachability simulation", True),
    "bash": ("Bash", "Requires isolated Linux runtime", False),
    "cpp": ("C++", "Requires isolated compiler", False),
    "java": ("Java", "Requires isolated JVM", False),
    "csharp": ("C#", "Requires isolated .NET runtime", False),
    "postgresql": ("PostgreSQL", "Requires isolated database", False),
    "mysql": ("MySQL", "Requires isolated database", False),
    "docker": ("Docker", "Requires isolated container lab", False),
    "terraform": ("Terraform", "Requires isolated infrastructure lab", False),
    "r": ("R", "Requires isolated research runtime", False),
    "julia": ("Julia", "Requires isolated research runtime", False),
}
DEPARTMENT_TOOLS = {
    "DS": ("python","sql","r","julia","json"),
    "DE": ("sql","python","json","yaml","postgresql","mysql","bash"),
    "FRT_DEV": ("html","css","javascript","typescript","json"),
    "BCK_DEV": ("python","javascript","typescript","sql","java","csharp","postgresql","mysql"),
    "FS_DEV": ("html","css","javascript","typescript","python","sql","postgresql"),
    "CLOUD": ("yaml","json","bash","docker","terraform","python"),
    "NET": ("network","python","yaml","json"),
    "CYBER": ("python","network","json","bash"),
    "RESEARCH": ("python","r","julia","sql"),
}
STARTERS = {
    "javascript": "function add(a, b) { return a + b; }\nconsole.log(add(2, 3));",
    "typescript": "function add(a: number, b: number): number { return a + b; }\nconsole.log(add(2, 3));",
    "html": '<h1>My page</h1>\n<p>Hello, BIH!</p>\n<label for="name">Name</label>\n<input id="name">',
    "css": "body { font-family: Arial; }\nh1 { color: #1d4ed8; }\n.card { padding: 16px; border: 1px solid #ccc; }",
    "sql": "SELECT name, score FROM students ORDER BY score DESC;",
    "json": '{\n  "name": "BIH",\n  "active": true\n}',
    "yaml": "name: BIH\nactive: true\n",
    "network": '{"nodes":["A","B","C"],"links":[["A","B"],["B","C"]],"from":"A","to":"C"}',
}
FUNCTION_TESTS = [{"name":"Addition","function":"add","args":[2,3],"expected":5},{"name":"Negative values","function":"add","args":[-3,2],"expected":-1}]

def tool_language(path):
    lower = path.lower()
    for term, language in (("typescript","typescript"), ("javascript","javascript"), ("/html/","html"), ("/css/","css"), ("/sql/","sql"), ("sql.md","sql"), ("yaml","yaml"), ("json","json"), ("python","python")):
        if term in lower:
            return language
    if path.startswith("DATA SCIENCE/"):
        return "python"
    return ""

@runtime_access
@never_cache
@require_GET
def engineering_studio(request):
    language = request.GET.get("language", "")
    if language and language not in TOOLS:
        raise Http404
    profile = getattr(request.user, "user_registration_table", None)
    preferred = DEPARTMENT_TOOLS.get(getattr(profile, "study_path", ""), ("python","javascript","sql"))
    ordered = list(dict.fromkeys(preferred + tuple(TOOLS)))
    tools = [{"id":key,"name":TOOLS[key][0],"description":TOOLS[key][1],"available":TOOLS[key][2],"recommended":key in preferred} for key in ordered]
    cases = FUNCTION_TESTS if language in {"javascript","typescript"} else ([{"name":"Three students","expected":[["Cleo",94],["Ada",82],["Ben",65]]}] if language=="sql" else [])
    return studio_response(request, "engineering_studio.html", {
        "tools":tools,"language":language,"selected":TOOLS.get(language),"starter":STARTERS.get(language,""),
        "cases":cases,"studio_cases_id":"engineering-cases","studio_id":"engineering-runner","python_target":"engineering-code",
    })
