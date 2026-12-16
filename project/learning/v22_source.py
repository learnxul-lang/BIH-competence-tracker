"""Source-faithful V2.2 renderer. Only the approved teaching projection is in Git.

Original independent questions, answer reveals and source lab instructions are
a pinned, compressed server-only package. Neither private HTML nor private JS
is part of the public catalogue or static assets.
"""
import base64
import binascii
import hashlib
import json
import os
import re
import zlib
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from django.utils.safestring import mark_safe

SOURCE_SHA256 = "e6e1f0e0fa150e48eafecc4533ad7f5b0d439724bc4414ed592b0294f77a588a"
PUBLIC_SHA256 = "e3b7704fbb11b800c1142e847a020e518635bd52d7093b64ec8102c16c2fd8ca"
MAX_PACK = 100_000
ROOT = Path(__file__).with_name("public_content")

# Supplemental source labs are attached to relevant existing Learn units.
# They do not replace official V3 submissions, marks or prerequisite gates.
EXTRAS = {
    "lab-01": ("source-overview",),
    "lab-08": ("source-lab-01", "source-lab-02"),
    "lab-13": ("source-lab-03",),
    "lab-16": ("source-lab-04",),
    "lab-24": ("source-lab-06",),
    "lab-25": ("source-lab-05",),
    "lab-29": ("source-lab-08",),
    "lab-30": ("source-lab-07",),
    "lab-34": ("source-lab-09",),
}

def setting(name):
    return getattr(settings, name, os.environ.get(name, ""))

def source_enabled():
    from .public_learning import enabled, flag
    return enabled() and (
        setting("BIH_V22_SOURCE_APPROVED_SHA256") == SOURCE_SHA256 or
        (settings.ENVIRONMENT in {"development", "test"} and flag("BIH_PUBLIC_LEARNING_PREVIEW"))
    )

@lru_cache(maxsize=1)
def source_manifest():
    raw = (ROOT / "v22_source.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != PUBLIC_SHA256:
        raise ValueError("V2.2 public source checksum mismatch")
    data = json.loads(raw)
    if data["source_sha256"] != SOURCE_SHA256 or len(data["lesson_ids"]) != 43:
        raise ValueError("V2.2 source manifest mismatch")
    return data

@lru_cache(maxsize=2)
def decode_private(encoded):
    if not encoded or len(encoded) > MAX_PACK:
        return None
    try:
        decompressor = zlib.decompressobj()
        raw = decompressor.decompress(base64.b64decode(encoded, validate=True), MAX_PACK + 1)
        if (len(raw) > MAX_PACK or not decompressor.eof or
                decompressor.unconsumed_tail or decompressor.unused_data):
            return None
        manifest = source_manifest()
        if hashlib.sha256(raw).hexdigest() != manifest["private_sha256"]:
            return None
        data = json.loads(raw)
        keys = {p["private"] for rows in manifest["parts"].values() for p in rows if "private" in p}
        if (data["source_sha256"] != SOURCE_SHA256 or set(data["blocks"]) != keys or
                not isinstance(data["runtime"], str) or
                not all(isinstance(v, str) for v in data["blocks"].values())):
            return None
        return data
    except (ValueError, TypeError, KeyError, binascii.Error, zlib.error):
        return None

def private_pack():
    return decode_private(setting("BIH_V22_PRIVATE_SOURCE")) if source_enabled() else None

def source_section(key, *, member=False, workspace=False):
    """Return trusted original blocks in original order, with heading adaptation.

    Call member=True exclusively after the learning access/prerequisite gate.
    Public callers never load or interpolate the private package.
    """
    if not source_enabled():
        return ""
    entries = source_manifest()["parts"].get(key, ())
    protected = private_pack() if member else None
    body = "\n".join(p.get("html", "") if "html" in p else
                     protected["blocks"].get(p["private"], "") if protected else ""
                     for p in entries)
    # Presentation-only branding: retain pinned source bytes and integrity checks.
    if key == "source-overview":
        body = body.replace("Python for Data — Common Foundations V2.2", "Common Data Foundations")
    if workspace:
        body = re.sub(r"<(/?)h([123])\b", lambda m: "<"+m[1]+"h"+str(4 if m[2] in {"1","2"} else 5), body)
    else:
        body = re.sub(r"<(/?)h1\b", r"<\1h2", body)
    return mark_safe(body.strip())

def unit_private_runtime(unit_key):
    """Only deliver the private source demo definitions needed by this unit."""
    protected = private_pack()
    if not protected:
        return ""
    from .foundation_expanded import UNIT_LESSONS
    from .public_learning import published_lessons
    approved = {row["id"] for row in published_lessons()}
    keys = [k for k in UNIT_LESSONS.get(unit_key, ()) if k in approved]
    if not keys:
        return ""
    # Extras require the mapped unit's approved teaching, not an unlocked public URL.
    if all(k in approved for k in UNIT_LESSONS[unit_key]):
        keys.extend(EXTRAS.get(unit_key, ()))
    body = "".join(source_section(k, member=True) for k in keys)
    needed = set(re.findall(r'data-v22-demo="([^"]+)"', body)) & set(source_manifest()["private_demo_ids"])
    if not needed:
        return ""
    lines = protected["runtime"].splitlines()
    selected = []
    for line in lines[1:-1]:
        match = re.search(r"\badd\('([^']+)'", line)
        if match and match[1] in needed:
            selected.append(line)
        elif "['lesson-completion']" in line and "lesson-completion" in needed:
            selected.append(line)
    return "\n".join([lines[0], *selected, lines[-1]])
