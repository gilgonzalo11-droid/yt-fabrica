"""F13 identity joins the original references, brand prompts and editorial roles."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BRAND = json.loads((ROOT / "brand_core/personaje.json").read_text(encoding="utf-8"))
REFERENCES = {
    ref["role"]: ref for ref in
    json.loads((ROOT / "assets/references/index.json").read_text(encoding="utf-8"))["references"]
}
EDITORIAL = json.loads((ROOT / "brand_core/trio_editorial.json").read_text(encoding="utf-8-sig"))
CHARACTER_IDS = tuple(REFERENCES)
DISPLAY_COLORS = {role: EDITORIAL[role]["display_hex"] for role in CHARACTER_IDS}
ROLE_LABELS = {role: (ref["label"], EDITORIAL[role]["narrative_role"]) for role, ref in REFERENCES.items()}


def normalize_character(value):
    key = str(value or "").strip().upper()
    return next((role for role in CHARACTER_IDS if key in (role, REFERENCES[role]["label"].upper(), *EDITORIAL[role]["aliases"])), "")
