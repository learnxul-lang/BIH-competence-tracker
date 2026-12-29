"""Accessible, self-contained symbols for FED101 public lessons."""
import json
from functools import lru_cache
from pathlib import Path
from django import template
from django.utils.html import format_html

register = template.Library()


@lru_cache(maxsize=1)
def symbol_catalogue():
    return json.loads((Path(__file__).resolve().parents[1] / "fed101_content" /
                       "visual_symbols_v231.json").read_text(encoding="utf-8"))


@register.simple_tag
def fed_icon(name):
    color = symbol_catalogue()["symbols"].get(name)
    if not color:
        return ""
    return format_html('<svg class="fed-symbol fed-symbol-{}" data-fed-symbol="{}" '
                       'viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
                       '<use href="#fed-symbol-{}"></use></svg>', color, name, name)


@register.simple_tag
def fed_concept(label):
    name = symbol_catalogue()["concepts"].get(str(label))
    return fed_icon(name) if name else ""


@register.simple_tag
def fed_diagram(kind):
    return fed_icon(symbol_catalogue()["diagram_types"].get(kind))
