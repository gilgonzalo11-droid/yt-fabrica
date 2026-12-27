"""Persistent visual references for Reinicia.

Reference assets stay under assets/references and are never copied into a
video's media folder. Previous uploads are retained when a new set is saved.
"""

import json
import os
import re
import uuid
from datetime import datetime

from PIL import Image

D = os.path.dirname(os.path.abspath(__file__))
REFERENCE_DIR = os.path.join(D, "assets", "references")
INDEX_PATH = os.path.join(REFERENCE_DIR, "index.json")
ROLES = ("EL_AHORA", "EL_MANANA", "EL_HOY")
MAX_IMAGE_BYTES = 15 * 1024 * 1024
ALLOWED_FORMATS = {"PNG": (".png", "image/png"), "JPEG": (".jpg", "image/jpeg"), "WEBP": (".webp", "image/webp")}


def _read_index():
    try:
        with open(INDEX_PATH, encoding="utf-8") as f:
            data = json.load(f)
        refs = data.get("references", [])
        return data if isinstance(refs, list) else {"version": 1, "references": []}
    except (OSError, ValueError, TypeError):
        return {"version": 1, "references": []}


def _write_index(data):
    os.makedirs(REFERENCE_DIR, exist_ok=True)
    temp_path = INDEX_PATH + ".tmp"
    with open(temp_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(temp_path, INDEX_PATH)


def list_references():
    data = _read_index()
    return [
        {**item, "exists": os.path.isfile(os.path.join(REFERENCE_DIR, item.get("file", "")))}
        for item in data.get("references", [])
    ]


def has_three_references():
    refs = list_references()
    by_role = {r.get("role"): r for r in refs if r.get("exists")}
    return all(role in by_role for role in ROLES)


def save_three_references(files):
    files = list(files or [])
    if len(files) != 3:
        raise ValueError("Seleccioná exactamente las 3 imágenes de referencia, en orden: El Ahora, El Mañana y El Hoy.")

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    new_refs = []
    os.makedirs(REFERENCE_DIR, exist_ok=True)
    for index, (role, upload) in enumerate(zip(ROLES, files), start=1):
        raw = upload.read(MAX_IMAGE_BYTES + 1)
        if not raw:
            raise ValueError(f"La referencia {index} está vacía.")
        if len(raw) > MAX_IMAGE_BYTES:
            raise ValueError(f"La referencia {index} supera el límite de 15 MB.")
        try:
            from io import BytesIO
            image = Image.open(BytesIO(raw))
            image.verify()
            image = Image.open(BytesIO(raw))
        except Exception as exc:
            raise ValueError(f"La referencia {index} no es una imagen PNG, JPG o WEBP válida.") from exc

        image_format = str(image.format or "").upper()
        if image_format not in ALLOWED_FORMATS:
            raise ValueError(f"La referencia {index} debe ser PNG, JPG o WEBP.")
        width, height = image.size
        if width < 64 or height < 64 or width > 10000 or height > 10000:
            raise ValueError(f"La referencia {index} tiene dimensiones fuera del rango permitido.")

        ext, mime = ALLOWED_FORMATS[image_format]
        file_name = f"ref_{index:02d}_{stamp}_{uuid.uuid4().hex[:8]}{ext}"
        with open(os.path.join(REFERENCE_DIR, file_name), "xb") as f:
            f.write(raw)
        source_name = os.path.basename(str(getattr(upload, "filename", "") or f"referencia_{index}{ext}"))
        source_name = re.sub(r"[\x00-\x1f]", "", source_name)[:160]
        new_refs.append({
            "role": role,
            "label": ("El Ahora", "El Mañana", "El Hoy")[index - 1],
            "file": file_name,
            "source_name": source_name,
            "mime_type": mime,
            "width": width,
            "height": height,
            "description": "",
            "uploaded_at": datetime.now().isoformat(timespec="seconds"),
        })

    previous = _read_index()
    _write_index({
        "version": 1,
        "updated_at": datetime.now().isoformat(timespec="seconds"),
        "references": new_refs,
        "previous_sets_retained": int(previous.get("previous_sets_retained", 0)) + (1 if previous.get("references") else 0),
    })
    return list_references()


def read_reference_bytes(reference):
    name = os.path.basename(str(reference.get("file", "")))
    if not name or name != reference.get("file"):
        raise ValueError("La ruta de la referencia no es válida.")
    path = os.path.realpath(os.path.join(REFERENCE_DIR, name))
    if os.path.commonpath([os.path.realpath(REFERENCE_DIR), path]) != os.path.realpath(REFERENCE_DIR):
        raise ValueError("La ruta de la referencia no es válida.")
    with open(path, "rb") as f:
        return f.read()


def save_descriptions(descriptions):
    data = _read_index()
    by_role = descriptions if isinstance(descriptions, dict) else {}
    for item in data.get("references", []):
        text = str(by_role.get(item.get("role"), "")).strip()
        if text:
            item["description"] = text[:2400]
    data["descriptions_updated_at"] = datetime.now().isoformat(timespec="seconds")
    _write_index(data)
    return list_references()


def descriptions_by_role():
    return {
        item.get("role"): item.get("description", "")
        for item in list_references()
        if item.get("exists") and item.get("description")
    }
