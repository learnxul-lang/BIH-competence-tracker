"""Execute trusted repository teaching examples only, never submitted learner code."""
import ast
import json
import os
import re
import subprocess
import sys
from pathlib import Path

root=Path(__file__).resolve().parents[1]/"project"/"learning"
env={**os.environ,"MPLBACKEND":"Agg","OPENBLAS_NUM_THREADS":"1","OMP_NUM_THREADS":"1"}
total=0
failures=[]
for module in range(1,7):
    path=root/("ds101_public.json" if module==1 else f"ds101_module{module:02}_public.json")
    rows=json.loads(path.read_text(encoding="utf-8"))
    for row in rows:
        for chunk in row["chunks"]:
            for index,code in enumerate(re.findall(r"\x60\x60\x60python\n([\s\S]*?)\x60\x60\x60",chunk["markdown"]),1):
                name=f"{row['key']}/{chunk['markdown'].splitlines()[0][:60]}/{index}"
                try:
                    ast.parse(code)
                    proc=subprocess.run([sys.executable,"-I","-c",code],env=env,capture_output=True,text=True,timeout=60)
                    if proc.returncode:
                        failures.append(f"{name}: {proc.stderr[-2500:]}")
                    else:
                        total+=1
                except (SyntaxError,subprocess.TimeoutExpired) as error:
                    failures.append(f"{name}: {error}")
print(f"DS101 executed {total} authored Python examples; {len(failures)} failed.")
if failures:
    print("\n".join(failures))
    raise SystemExit(1)
