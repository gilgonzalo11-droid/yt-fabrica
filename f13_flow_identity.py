"""Request-bound Flow staging and recovery for F13, independent of download order."""
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import threading
import time
from uuid import uuid4

from PIL import Image, ImageOps
from io import BytesIO

from media_tools import atomic_write_json

FOLDER = re.compile(r"f13id-([a-f0-9]{20})")
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
MAX_BATCH_SIZE = 23
VERIFICATION_STATES = frozenset({"VERIFIED", "ALREADY_CORRECT", "UNVERIFIED", "FAILED", "NOT_APPLICABLE", "PENDING"})
ROOT = Path(__file__).resolve().parent
_MUTATION_LOCK = threading.RLock()
BRIDGE_RECEIPTS = ROOT / "work" / "f13_flow_receipts"


def trace(folder, event, detail=""):
    if not FOLDER.fullmatch(folder):
        return
    BRIDGE_RECEIPTS.mkdir(parents=True, exist_ok=True)
    with (BRIDGE_RECEIPTS / f"{folder}.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(json.dumps({"at": datetime.now(timezone.utc).isoformat(), "event": event,
                                 "detail": str(detail)[:1200]}, ensure_ascii=True) + "\n")


def bridge_receipt(folder):
    return read(BRIDGE_RECEIPTS / f"{folder}.json") if FOLDER.fullmatch(folder) else {}


def record_bridge_receipt(folder, state, error="", **details):
    if not FOLDER.fullmatch(folder):
        raise ValueError("Invalid Flow folder")
    BRIDGE_RECEIPTS.mkdir(parents=True, exist_ok=True)
    atomic_write_json(str(BRIDGE_RECEIPTS / f"{folder}.json"), {
        **bridge_receipt(folder), **details, "state": state, "error": error,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    })
    trace(folder, state, error)


def pending_batches(project, scene_numbers):
    requested = {str(n) for n in scene_numbers}
    for checkpoint in sorted((Path(project) / "flow_f13_checkpoints").glob("f13id-*.json")):
        previous = read(checkpoint)
        if previous.get("folder") != checkpoint.stem:
            raise ValueError("Checkpoint Flow ilegible; despacho detenido para evitar duplicados.")
        if previous.get("status") == "prepared":
            continue
        if requested & {str(n) for n in unresolved_scene_numbers([previous])}:
            yield previous


def unresolved_scene_numbers(batches):
    unresolved = set()
    for batch in batches:
        receipt = bridge_receipt(batch.get("folder", ""))
        if receipt.get("state") != "not_submitted":
            unresolved.update(int(n) for n in (batch.get("requests") or {})
                              if n not in (batch.get("accepted") or {})
                              and int(n) not in (receipt.get("not_submitted_scenes") or []))
    return unresolved


def reconciled_scene_numbers(folder):
    return {n for _, result in reconciliation_results(folder)
            for n in result.get("found", []) if type(n) is int}


def reconciliation_results(folder):
    if not FOLDER.fullmatch(folder):
        return
    try:
        lines = (BRIDGE_RECEIPTS / f"{folder}.jsonl").read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for line in lines:
        try:
            entry = json.loads(line)
            if entry.get("event") == "reconciliacion":
                result = json.loads(entry["detail"]).get("result") or {}
                if result.get("ok") is True:
                    yield datetime.fromisoformat(entry["at"]).timestamp(), result
        except (KeyError, TypeError, ValueError, AttributeError):
            continue


def read(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}


def split_pending(scenes, batch_size=MAX_BATCH_SIZE, provider_limit=MAX_BATCH_SIZE):
    limit = max(1, min(MAX_BATCH_SIZE, int(batch_size or MAX_BATCH_SIZE), int(provider_limit or MAX_BATCH_SIZE)))
    return [scenes[start:start+limit] for start in range(0, len(scenes), limit)]


def _config_compat_key(row):
    asset_type = str(row.get("asset_type") or ("video" if "video" in str(row.get("mode") or "").lower() else "image")).strip().lower()
    mode = str(row.get("mode") or ("textToVideo" if asset_type == "video" else "textToImage")).strip()
    model = str(row.get("model") or ("Veo 3.1 - Lite" if asset_type == "video" else "Nano Banana 2.1")).strip()
    aspect = str(row.get("aspect_ratio") or row.get("aspectRatio") or "16:9").strip()
    outputs = int(row.get("outputs") or 1)
    quality = str(row.get("quality") or ("720p" if asset_type == "video" else "default")).strip()
    vres = str(row.get("video_resolution") or ("720p" if asset_type == "video" else "")).strip()
    refs = row.get("reference_images") or []
    ref_sig = tuple(sorted(str(x) for x in refs)) if isinstance(refs, list) else (str(refs),)
    return (asset_type, mode, model, aspect, outputs, quality, vres, ref_sig)


def plan_batches(items, *, max_batch_size=MAX_BATCH_SIZE):
    """Group independent compatible prompts into batches of at most 23 (never >= 24).

    Separates only prompts with incompatible settings (asset_type/mode/model/aspect/outputs/quality/refs)
    or prompts declaring explicit sequential dependencies (`depends_on`).
    Examples: 23 -> [23]; 40 -> [23, 17]; 60 -> [23, 23, 14].
    """
    cap = int(max_batch_size or MAX_BATCH_SIZE)
    if cap < 1 or cap > MAX_BATCH_SIZE:
        raise ValueError(f"max_batch_size debe estar entre 1 y {MAX_BATCH_SIZE} (nunca >= 24); recibido: {cap}")
    if not items:
        return []

    # Partition into dependency waves first (wave 0 = independent prompts, wave k = dependent on wave < k)
    independent = []
    dependent = []
    for row in items:
        deps = row.get("depends_on")
        if deps:
            dependent.append(row)
        else:
            independent.append(row)

    batches = []
    # Group compatible independent prompts preserving first-seen config order
    grouped = {}
    group_order = []
    for row in independent:
        ckey = _config_compat_key(row)
        if ckey not in grouped:
            grouped[ckey] = []
            group_order.append(ckey)
        grouped[ckey].append(row)

    for ckey in group_order:
        rows = grouped[ckey]
        for start in range(0, len(rows), cap):
            chunk = rows[start:start + cap]
            batches.append({
                "batch_index": len(batches) + 1,
                "asset_type": ckey[0],
                "mode": ckey[1],
                "model": ckey[2],
                "aspect_ratio": ckey[3],
                "outputs": ckey[4],
                "quality": ckey[5],
                "video_resolution": ckey[6],
                "references_count": len(ckey[7]),
                "has_dependencies": False,
                "count": len(chunk),
                "items": chunk,
            })

    # Dependent prompts stay in sequential single/compatible follow-up waves after their prerequisites
    for row in dependent:
        ckey = _config_compat_key(row)
        batches.append({
            "batch_index": len(batches) + 1,
            "asset_type": ckey[0],
            "mode": ckey[1],
            "model": ckey[2],
            "aspect_ratio": ckey[3],
            "outputs": ckey[4],
            "quality": ckey[5],
            "video_resolution": ckey[6],
            "references_count": len(ckey[7]),
            "has_dependencies": True,
            "depends_on": row.get("depends_on"),
            "count": 1,
            "items": [row],
        })

    total = len(batches)
    for b in batches:
        b["batch_total"] = total
    return batches


def prepare(project, scenes, *, allow_replacement=False):
    project = Path(project)
    if len(scenes) > MAX_BATCH_SIZE:
        raise ValueError(f"Un lote Flow admite máximo {MAX_BATCH_SIZE} prompts (recibido: {len(scenes)}).")
    nonce = uuid4().hex[:20]
    folder = f"f13id-{nonce}"
    bindings = {}
    for row in scenes:
        number = int(row["escena_num"])
        if number < 1 or number > 999 or number in bindings:
            raise ValueError("Identidad de escena Flow inválida o duplicada.")
        asset_type = str(row.get("asset_type") or ("video" if "video" in str(row.get("mode") or "").lower() else "image")).strip().lower()
        ext = ".mp4" if asset_type == "video" else ".png"
        target = project / "media" / f"escena_{number:03d}{ext}"
        before = sha256(target.read_bytes()).hexdigest() if allow_replacement and target.is_file() else None
        mode = str(row.get("mode") or ("textToVideo" if asset_type == "video" else "textToImage")).strip()
        model = str(row.get("model") or ("Veo 3.1 - Lite" if asset_type == "video" else "Nano Banana 2.1")).strip()
        req_cfg = {
            "mode": mode,
            "aspect_ratio": str(row.get("aspect_ratio") or row.get("aspectRatio") or "16:9"),
            "outputs": int(row.get("outputs") or 1),
            "quality": str(row.get("quality") or ("720p" if asset_type == "video" else "default")),
            "video_resolution": str(row.get("video_resolution") or ("720p" if asset_type == "video" else "")),
            "references_count": len(row.get("reference_images") or []),
        }
        bindings[number] = {
            "request_id": f"F13REQ{nonce.upper()}N{number:03d}X",
            "episode": project.name,
            "scene": number,
            "asset_id": str(row.get("asset_id") or f"escena_{number:03d}"),
            "asset_type": asset_type,
            "model": model,
            "requested_config": req_cfg,
            "generation_status": "prepared",
            "downloaded_file": "",
            "verification_status": "PENDING",
            "prompt_sha256": sha256(str(row["prompt"]).encode("utf-8")).hexdigest(),
            "replace_sha256": before,
        }
    target = project / "flow_f13_checkpoints" / f"{folder}.json"
    batch = {
        "schema_version": 2,
        "episode": project.name,
        "folder": folder,
        "max_batch_size": MAX_BATCH_SIZE,
        "scene_numbers": list(bindings),
        "requests": {str(k): v for k, v in bindings.items()},
        "accepted": {},
        "status": "prepared",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    atomic_write_json(str(target), batch)
    return batch


def image_signature(path):
    with Image.open(path) as source:
        width, height = source.size
        if min(width, height) < 64 or width * height > 16_000_000:
            raise ValueError("invalid_dimensions")
        im = ImageOps.exif_transpose(source).convert("RGB")
        miniature = im.resize((16, 9), Image.Resampling.LANCZOS)
        sample = miniature.tobytes()
        return (width, height, sha256(im.tobytes()).hexdigest(), sample)


def near(left, right, threshold=2.6):
    if left[2] == right[2]:
        return True
    return sum(abs(a-b) for a,b in zip(left[3], right[3])) / len(left[3]) <= threshold


def stage_result(downloads, folder, scene, request_id, media_id, raw):
    """Called by the bridge overlay. Only staged PNG + receipt can become scene media."""
    match = FOLDER.fullmatch(folder)
    if not match or not isinstance(raw, bytes) or not 128 <= len(raw) <= 16 * 1024 * 1024:
        return {"ok": False, "rejected": True, "error": "invalid_capture"}
    staging = Path(downloads).resolve() / folder
    if staging.is_symlink():
        return {"ok": False, "rejected": True, "error": "invalid_staging"}
    staging.mkdir(exist_ok=True)
    valid_binding = (1 <= scene <= 999 and request_id == f"F13REQ{match[1].upper()}N{scene:03d}X"
                     and isinstance(media_id, str) and 1 <= len(media_id) <= 240)
    scope = staging if valid_binding else staging / "quarantine"
    scope.mkdir(exist_ok=True)
    name = request_id if valid_binding else f"unverified-{uuid4().hex}"
    target = scope / f"{name}.png"
    temp = scope / f".{name}-{uuid4().hex}.tmp"
    try:
        with Image.open(BytesIO(raw)) as source:
            width, height = source.size
            if min(width,height) < 64 or width * height > 16_000_000:
                raise ValueError("invalid_dimensions")
            ImageOps.exif_transpose(source).convert("RGB").save(temp, format="PNG", compress_level=3)
        checksum = sha256(temp.read_bytes()).hexdigest()
        receipt = scope / f"{name}.receipt.json"
        if target.exists() and sha256(target.read_bytes()).hexdigest() != checksum:
            quarantine = staging / "quarantine"
            quarantine.mkdir(exist_ok=True)
            os.replace(temp, quarantine / f"conflicting-result-{uuid4().hex}.png")
            return {"ok": False, "rejected": True, "error": "conflicting_result"}
        os.replace(temp, target)
        if valid_binding:
            atomic_write_json(str(receipt), {"folder": folder, "scene_number": scene, "request_id": request_id,
                                             "media_id": media_id, "sha256": checksum})
            trace(folder, "descarga_verificada", f"{request_id} {media_id} {checksum}")
            return {"ok": True, "saved": str(target)}
        return {"ok": False, "rejected": True, "error": "unverified_identity"}
    except (OSError, ValueError):
        return {"ok": False, "rejected": True, "error": "invalid_image"}
    finally:
        temp.unlink(missing_ok=True)


class BatchCollector:
    def __init__(self, project, downloads, job, references=None, signature_cache=None):
        self.project = Path(project)
        self.folder = job["folder"]
        if not FOLDER.fullmatch(self.folder):
            raise ValueError("Lote sin identidad P3.3.")
        self.staging = Path(downloads).resolve() / self.folder
        self.path = self.project / "flow_f13_checkpoints" / f"{self.folder}.json"
        self.batch = read(self.path)
        if self.batch.get("folder") != self.folder:
            raise ValueError("Checkpoint de Flow inexistente.")
        self.media = self.project / "media"
        self.media.mkdir(exist_ok=True)
        self.references = []
        self.signatures = {}
        self.signature_cache = signature_cache if signature_cache is not None else {}
        self.rejects = Counter(self.batch.get("rejects", {}))
        for path in references if references is not None else (ROOT / "assets/references").glob("*"):
            if Path(path).suffix.lower() in IMAGE_SUFFIXES:
                try:
                    self.references.append(image_signature(path))
                except (OSError, ValueError):
                    continue
        for path in self.media.glob("escena_*"):
            if path.suffix.lower() in IMAGE_SUFFIXES:
                try:
                    stat = path.stat()
                    key = (path, stat.st_mtime_ns, stat.st_size)
                    if key not in self.signature_cache:
                        self.signature_cache[key] = image_signature(path)
                    self.signatures[path.stem] = self.signature_cache[key]
                except (OSError, ValueError):
                    continue

    def _quarantine(self, files, reason):
        target = self.staging / "quarantine"
        target.mkdir(exist_ok=True)
        for path in files:
            if path.is_file() and path.resolve().parent == self.staging.resolve():
                os.replace(path, target / f"{reason}-{uuid4().hex[:8]}-{path.name}")
        self.rejects[reason] += 1

    def scan(self, *, final=False):
        with _MUTATION_LOCK:
            latest = read(self.path)
            if latest.get("folder") == self.folder:
                self.batch = latest
                self.rejects.update({k: max(0, n-self.rejects[k]) for k,n in latest.get("rejects",{}).items()})
            return self._scan(final=final)

    def finish_poll(self, expected):
        with _MUTATION_LOCK:
            paths = self.scan(final=True)
            self.batch["status"] = "finished" if len(paths) == expected else "awaiting_result"
            atomic_write_json(str(self.path), self.batch)
            return paths

    def _scan(self, *, final):
        if self.staging.is_symlink() or not self.staging.is_dir():
            return self.paths()
        changed = False
        accepted = self.batch["accepted"]
        requests = self.batch["requests"]
        for receipt in sorted(self.staging.glob("*.receipt.json")):
            if receipt.is_symlink():
                continue
            row = read(receipt)
            number = str(row.get("scene_number") or "")
            request = requests.get(number, {})
            key = row.get("request_id", "")
            valid_id = (key and key == request.get("request_id") and receipt.name == f"{key}.receipt.json"
                        and row.get("folder") == self.folder and row.get("media_id"))
            image = self.staging / (receipt.name.removesuffix(".receipt.json") + ".png")
            if not valid_id or image.is_symlink():
                self._quarantine([receipt, image], "unverified_identity")
            elif not image.is_file() and not final:
                continue
            else:
                try:
                    self._accept(number, row, image, request, accepted)
                except (OSError, ValueError) as exc:
                    reason = str(exc) if str(exc) in {"hash_mismatch", "reference_clone", "duplicate",
                              "existing_media", "invalid_dimensions", "invalid_aspect_ratio", "staging_not_png"} else "invalid_image"
                    self._quarantine([receipt, image], reason)
                else:
                    # The verification receipt is durable independently of the extension or service.
                    atomic_write_json(str(self.path), self.batch)
                    receipt.unlink(missing_ok=True)
                    image.unlink(missing_ok=True)
            changed = True
        if final:
            for image in self.staging.iterdir():
                if (image.is_file() and image.suffix.lower() in IMAGE_SUFFIXES and not image.is_symlink()
                        and time.time()-image.stat().st_mtime >= 8):
                    self._quarantine([image], "missing_receipt")
                    changed = True
        if changed:
            self.batch["rejects"] = dict(self.rejects)
            atomic_write_json(str(self.path), self.batch)
        return self.paths()

    def _accept(self, number, row, image, request, accepted):
        with image.open("rb") as stream:
            if stream.read(8) != b"\x89PNG\r\n\x1a\n":
                raise ValueError("staging_not_png")
        checksum = sha256(image.read_bytes()).hexdigest()
        if checksum != row.get("sha256"):
            raise ValueError("hash_mismatch")
        signature = image_signature(image)
        req_ar = str(((request or {}).get("requested_config") or {}).get("aspect_ratio") or "16:9").strip()
        target_ratio = {"16:9": 16/9, "9:16": 9/16, "1:1": 1.0, "4:3": 4/3, "3:4": 3/4}.get(req_ar, 16/9)
        if abs(signature[0] / signature[1] - target_ratio) > .14:
            raise ValueError("invalid_aspect_ratio")
        if any(near(signature, ref) for ref in self.references):
            raise ValueError("reference_clone")
        name = f"escena_{int(number):03d}"
        if (any(near(signature, ref) for scene, ref in self.signatures.items() if scene != name)
                or any(item["media_id"] == row["media_id"] for scene,item in accepted.items() if scene != number)):
            raise ValueError("duplicate")
        dest = self.media / f"{name}.png"
        if dest.is_symlink():
            raise ValueError("existing_media")
        existing = sha256(dest.read_bytes()).hexdigest() if dest.is_file() else None
        if existing != checksum:
            if existing and existing != request.get("replace_sha256"):
                raise ValueError("existing_media")
            temp = dest.with_name(f".{name}-{uuid4().hex}.tmp")
            try:
                temp.write_bytes(image.read_bytes())
                if existing:
                    if sha256(dest.read_bytes()).hexdigest() != existing:
                        raise ValueError("existing_media")
                    os.replace(temp, dest)
                else:
                    os.link(temp, dest)
            finally:
                temp.unlink(missing_ok=True)
        accepted[number] = {"request_id": row["request_id"], "media_id": row["media_id"], "sha256": checksum, "downloaded_file": str(dest), "verification_status": "VERIFIED"}
        if isinstance(request, dict):
            request["generation_status"] = "verified"
            request["downloaded_file"] = str(dest)
            request["verification_status"] = "VERIFIED"
            request["media_id"] = row["media_id"]
            request["sha256"] = checksum
        trace(self.folder, "asociada", f"{row['request_id']} {dest.name} {checksum}")
        self.signatures[name] = signature
        stat = dest.stat()
        self.signature_cache[(dest, stat.st_mtime_ns, stat.st_size)] = signature

    def paths(self):
        return [str(self.media / f"escena_{int(n):03d}.png") for n in self.batch["accepted"]
                if (self.media / f"escena_{int(n):03d}.png").is_file()]


def mark_batch_submitted(project, folder, bridge_response=None):
    """Transition a prepared checkpoint to submitted so pending_batches() guards against duplicate sends."""
    path = Path(project) / "flow_f13_checkpoints" / f"{folder}.json"
    batch = read(path)
    if batch.get("folder") != folder:
        return {}
    batch["status"] = "submitted"
    batch["submitted_at"] = datetime.now(timezone.utc).isoformat()
    if isinstance(bridge_response, dict):
        batch["bridge_ack"] = {
            "ok": bool(bridge_response.get("ok")),
            "queued": bridge_response.get("queued"),
            "order_id": bridge_response.get("order_id") or bridge_response.get("id") or "",
        }
    for req in (batch.get("requests") or {}).values():
        if isinstance(req, dict) and req.get("generation_status") in (None, "", "prepared"):
            req["generation_status"] = "submitted"
    atomic_write_json(str(path), batch)
    trace(folder, "submitted", f"scenes={len(batch.get('requests') or {})}")
    return batch


def _validate_existing_media_file(path, asset_type="image"):
    p = Path(path)
    if not p.is_file() or p.is_symlink():
        return None
    try:
        size = p.stat().st_size
        if asset_type == "video":
            if size < 4096:
                return None
            with p.open("rb") as fh:
                head = fh.read(32)
            if b"ftyp" not in head:
                return None
            return {
                "path": str(p),
                "size_bytes": size,
                "sha256": sha256(p.read_bytes()).hexdigest(),
                "asset_type": "video",
            }
        with Image.open(p) as im:
            w, h = im.size
            if min(w, h) < 64:
                return None
            im.verify()
        return {
            "path": str(p),
            "width": w,
            "height": h,
            "size_bytes": size,
            "sha256": sha256(p.read_bytes()).hexdigest(),
            "asset_type": "image",
        }
    except Exception:
        return None


def find_existing_verified_asset(project, *, scene_num=None, asset_id="", prompt_sha256="", asset_type="image"):
    """Locate an already-verified local asset for this exact scene/asset_id/prompt without cross-scene mixing."""
    proj = Path(project)
    atype = str(asset_type or "image").strip().lower()
    exts = (".mp4", ".mov", ".webm") if atype == "video" else (".png", ".jpg", ".jpeg", ".webp")
    scene_str = str(int(scene_num)) if scene_num is not None else ""

    # 1. Verified F13 checkpoint records (strictly same scene or same prompt_sha256)
    ckpt_dir = proj / "flow_f13_checkpoints"
    if ckpt_dir.is_dir():
        for ckpt in sorted(ckpt_dir.glob("f13id-*.json"), reverse=True):
            data = read(ckpt)
            accepted = data.get("accepted") or {}
            requests = data.get("requests") or {}
            if scene_str and scene_str in accepted:
                acc = accepted[scene_str]
                req = requests.get(scene_str) or {}
                if not prompt_sha256 or not req.get("prompt_sha256") or req.get("prompt_sha256") == prompt_sha256:
                    cand_path = acc.get("downloaded_file") or str(proj / "media" / f"escena_{int(scene_str):03d}{exts[0]}")
                    info = _validate_existing_media_file(cand_path, atype)
                    if info and (not acc.get("sha256") or acc.get("sha256") == info["sha256"]):
                        return {
                            **info,
                            "reuse_source": "checkpoint_accepted",
                            "folder": data.get("folder", ""),
                            "request_id": acc.get("request_id") or req.get("request_id", ""),
                            "media_id": acc.get("media_id", ""),
                        }
            if prompt_sha256:
                for sc_k, req in requests.items():
                    if not isinstance(req, dict) or req.get("prompt_sha256") != prompt_sha256:
                        continue
                    dl_file = req.get("downloaded_file") or (accepted.get(sc_k) or {}).get("downloaded_file") or ""
                    if dl_file:
                        info = _validate_existing_media_file(dl_file, atype)
                        if info:
                            return {
                                **info,
                                "reuse_source": "checkpoint_prompt_match",
                                "folder": data.get("folder", ""),
                                "request_id": req.get("request_id", ""),
                                "media_id": req.get("media_id") or (accepted.get(sc_k) or {}).get("media_id", ""),
                            }

    # 2. Exact asset_id file in flow_assets/
    clean_id = re.sub(r"[^A-Za-z0-9._-]+", "_", str(asset_id or "").strip()).strip("_")
    fdir = proj / "flow_assets"
    if clean_id and fdir.is_dir():
        for ext in exts:
            cand = fdir / f"{clean_id}{ext}"
            info = _validate_existing_media_file(cand, atype)
            if info:
                return {**info, "reuse_source": "flow_assets_exact_id", "asset_id": clean_id}

    # 3. Exact scene file in media/escena_NNN.<ext>
    if scene_str:
        mdir = proj / "media"
        if mdir.is_dir():
            for ext in exts:
                cand = mdir / f"escena_{int(scene_str):03d}{ext}"
                info = _validate_existing_media_file(cand, atype)
                if info:
                    return {**info, "reuse_source": "media_scene_file", "scene": int(scene_str)}

    # 4. Prior flow_queue.json recorded verified file matching asset_id or prompt_sha256
    qpath = fdir / "flow_queue.json"
    if qpath.is_file():
        qdata = read(qpath)
        for it in qdata.get("items") or []:
            if not isinstance(it, dict):
                continue
            same_id = clean_id and str(it.get("asset_id") or it.get("request_id") or "") == clean_id
            same_hash = prompt_sha256 and str(it.get("prompt_sha256") or "") == prompt_sha256
            if not (same_id or same_hash):
                continue
            dl_file = it.get("downloaded_file") or ""
            if dl_file:
                info = _validate_existing_media_file(dl_file, atype)
                if info:
                    return {
                        **info,
                        "reuse_source": "flow_queue_manifest",
                        "request_id": it.get("request_id", ""),
                    }
    return None


def recover(project, downloads, *, exclude_live_folder="", only_scene_numbers=None):
    results = []
    signatures = {}
    selected = None if only_scene_numbers is None else {str(n) for n in only_scene_numbers}
    for checkpoint in sorted((Path(project) / "flow_f13_checkpoints").glob("f13id-*.json")):
        if not (Path(downloads) / checkpoint.stem).is_dir():
            continue
        job = read(checkpoint)
        if job.get("folder") != checkpoint.stem or job.get("status") == "prepared":
            continue
        if selected is not None and not set(job.get("requests") or {}).issubset(selected):
            continue
        collector = BatchCollector(project, downloads, job, signature_cache=signatures)
        results.extend(collector.scan(final=job.get("status") == "finished" and job["folder"] != exclude_live_folder))
    return results
