"""Connect Reinicia Studio to the user's installed Flow automation extension.

The extension source is external and is never edited by this module. Studio
starts its bundled localhost bridge when needed, queues image prompts, then
copies the extension's Downloads outputs into the matching project scenes.
"""

import json
import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import requests
from PIL import Image
import security_utils

D = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(D, "config.json")
API = "http://127.0.0.1:5050"


def _bridge_headers(extra=None):
    return security_utils.studio_auth_headers(extra)


def _f13(project):
    from artifact_integrity import is_f13_project
    return is_f13_project(project)


def _f13_classic_adapter_enabled():
    """F13 never uses the legacy adapter; classic projects retain their own protocol path."""
    return False


def _f13_classic_folder(project_path):
    from uuid import uuid4
    slug = _safe_folder(project_path).removeprefix("reinicia_")[:34]
    return f"f13c_{slug}_{uuid4().hex[:8]}"


def _collect_reference_signatures():
    from f13_flow_identity import IMAGE_SUFFIXES, image_signature
    sigs = []
    ref_dir = Path(D) / "assets" / "references"
    if not ref_dir.is_dir():
        return sigs
    for p in sorted(ref_dir.glob("*")):
        if p.suffix.lower() in IMAGE_SUFFIXES:
            try:
                sigs.append(image_signature(p))
            except (OSError, ValueError):
                continue
    return sigs


def _collect_media_signatures(media_dir, exclude_scene_num=None):
    from f13_flow_identity import IMAGE_SUFFIXES, image_signature
    sigs = {}
    if not media_dir or not os.path.isdir(media_dir):
        return sigs
    for fn in sorted(os.listdir(media_dir)):
        m = re.match(r"^escena_0*(\d+)\.(?:png|jpg|jpeg|webp)$", fn, re.I)
        if not m:
            continue
        sc_n = int(m.group(1))
        if exclude_scene_num is not None and sc_n == int(exclude_scene_num):
            continue
        fp = os.path.join(media_dir, fn)
        if os.path.isfile(fp) and os.path.getsize(fp) >= 128 and Path(fp).suffix.lower() in IMAGE_SUFFIXES:
            try:
                sigs[sc_n] = image_signature(fp)
            except (OSError, ValueError):
                continue
    return sigs


FLOW_SCENE_MANIFEST_FILE = "flow_scene_manifest.json"
FLOW_SCENE_STATES = frozenset((
    "pending_submit",
    "submitted",
    "generating",
    "generated",
    "pending_download",
    "downloading",
    "download_interrupted",
    "downloaded",
    "verified",
    "failed",
    "uncertain",
))


def load_flow_scene_manifest(project_path):
    """Read durable per-scene Flow state manifest without mutating disk."""
    mp = os.path.join(project_path, FLOW_SCENE_MANIFEST_FILE)
    if not os.path.isfile(mp):
        return {"schema_version": 1, "scenes": {}, "updated_at": ""}
    try:
        with open(mp, encoding="utf-8-sig") as fh:
            data = json.load(fh)
        if isinstance(data, dict) and isinstance(data.get("scenes"), dict):
            return data
    except (OSError, ValueError):
        pass
    return {"schema_version": 1, "scenes": {}, "updated_at": ""}


def reconcile_flow_scene_manifest(
    project_path,
    flow_scenes=None,
    *,
    updates=None,
    active_folder="",
    persist=True,
):
    """Persist truthful per-scene Flow states reconciled against verified PNG files on disk."""
    from hashlib import sha256
    from media_tools import atomic_write_json

    doc = load_flow_scene_manifest(project_path)
    scenes_map = dict(doc.get("scenes") or {})
    media_dir = os.path.join(project_path, "media")
    now_iso = datetime.now().isoformat(timespec="seconds")

    if flow_scenes is None:
        sb_path = os.path.join(project_path, "storyboard_continuidad.json")
        if os.path.isfile(sb_path):
            try:
                with open(sb_path, encoding="utf-8-sig") as fh:
                    sb = json.load(fh)
                flow_scenes = [
                    s for s in (sb.get("scenes") or sb.get("escenas") or [])
                    if str(s.get("recurso_visual", "FLOW_IMAGE")).upper() == "FLOW_IMAGE"
                ]
            except (OSError, ValueError):
                flow_scenes = []
        else:
            flow_scenes = []

    expected_nums = []
    for row in flow_scenes or []:
        try:
            n = int(row.get("escena_num", 0))
        except (TypeError, ValueError):
            continue
        if n > 0:
            expected_nums.append(n)
            key = str(n)
            entry = dict(scenes_map.get(key) or {"scene_num": n, "state": "pending_submit", "retries": 0})
            entry["scene_num"] = n
            if row.get("scene_id"):
                entry["scene_id"] = str(row["scene_id"])
            scenes_map[key] = entry

    for k_raw, patch in (updates or {}).items():
        if not isinstance(patch, dict):
            continue
        key = str(int(k_raw))
        entry = dict(scenes_map.get(key) or {"scene_num": int(k_raw), "state": "pending_submit", "retries": 0})
        new_st = str(patch.get("state") or entry.get("state") or "pending_submit")
        if new_st in FLOW_SCENE_STATES:
            entry["state"] = new_st
        for fk, fv in patch.items():
            if fk != "state":
                entry[fk] = fv
        if active_folder:
            entry["folder"] = active_folder
        entry["updated_at"] = now_iso
        scenes_map[key] = entry

    # Real disk media always wins as verified truth (never stale counters).
    for key, entry in list(scenes_map.items()):
        try:
            n = int(entry.get("scene_num") or key)
        except (TypeError, ValueError):
            continue
        existing = _scene_media_exists(media_dir, n)
        if existing and _valid_image(existing):
            try:
                f_bytes = Path(existing).read_bytes()
                entry["state"] = "verified"
                entry["media_file"] = os.path.relpath(existing, project_path).replace("\\", "/")
                entry["bytes"] = len(f_bytes)
                entry["sha256"] = sha256(f_bytes).hexdigest()
                entry["rejected_reason"] = ""
                entry["interrupt_reason"] = ""
                entry["updated_at"] = entry.get("updated_at") or now_iso
            except OSError:
                pass
        elif entry.get("state") == "verified":
            entry["state"] = "pending_submit"
            entry["media_file"] = ""
            entry["sha256"] = ""
            entry["updated_at"] = now_iso
        scenes_map[key] = entry

    counts = {}
    for entry in scenes_map.values():
        st_name = str(entry.get("state") or "pending_submit")
        counts[st_name] = counts.get(st_name, 0) + 1

    out = {
        "schema_version": 1,
        "project_id": os.path.basename(os.path.abspath(project_path)),
        "active_folder": active_folder or str(doc.get("active_folder") or ""),
        "total_required": len(expected_nums) if expected_nums else len(scenes_map),
        "counts": counts,
        "scenes": scenes_map,
        "updated_at": now_iso,
    }
    if persist and os.path.isdir(project_path):
        atomic_write_json(os.path.join(project_path, FLOW_SCENE_MANIFEST_FILE), out)
    return out


def _quarantine_staging_file(candidate_path, scene_num, reason):
    """Move a rejected Flow download into quarantine/ with reason metadata instead of deleting it."""
    if not candidate_path or not os.path.isfile(candidate_path):
        return ""
    try:
        from media_tools import atomic_write_json
        src = Path(candidate_path)
        q_dir = src.parent / "quarantine"
        q_dir.mkdir(parents=True, exist_ok=True)
        safe_reason = re.sub(r"[^a-zA-Z0-9_.-]+", "_", str(reason or "rejected"))[:40]
        dest = q_dir / f"sc{int(scene_num):03d}_{safe_reason}_{src.name}"
        if dest.exists():
            dest = q_dir / f"sc{int(scene_num):03d}_{safe_reason}_{int(time.time())}_{src.name}"
        shutil.move(str(src), str(dest))
        atomic_write_json(
            str(dest) + ".meta.json",
            {
                "scene_num": int(scene_num),
                "reason": str(reason or "rejected"),
                "original_path": str(src),
                "quarantined_at": datetime.now().isoformat(timespec="seconds"),
            },
        )
        return str(dest)
    except Exception:
        return ""


def reset_bridge_stale_error():
    """Clear a stale recoverable error on :5050 ONLY when the bridge is idle (queued==0)."""
    try:
        resp = requests.post(f"{API}/v1/automaton/reset_error", json={}, headers=_bridge_headers(), timeout=4)
        if resp.ok:
            return resp.json()
        return {"ok": False, "cleared": False, "status_code": resp.status_code}
    except (requests.RequestException, ValueError) as exc:
        return {"ok": False, "cleared": False, "error": str(exc)}


def _validate_and_commit_classic_f13_scene(
    candidate_path,
    project_path,
    scene_num,
    ref_signatures,
    media_signatures,
    seen_md5s,
    *,
    replace_sha256=None,
):
    """Validate a downloaded Flow image (valid PNG, 16:9, non-reference, non-duplicate) and atomically commit it."""
    from hashlib import sha256
    from uuid import uuid4
    from f13_flow_identity import image_signature, near

    if not candidate_path or not os.path.isfile(candidate_path) or os.path.getsize(candidate_path) < 128:
        return False, "missing_or_empty", ""
    if not _valid_image(candidate_path):
        return False, "invalid_image", ""
    try:
        sig = image_signature(candidate_path)
    except (OSError, ValueError) as exc:
        return False, str(exc) or "invalid_dimensions", ""
    if abs(sig[0] / sig[1] - 16 / 9) > 0.24:
        return False, "invalid_aspect_ratio", ""
    if any(near(sig, rsig, threshold=2.6) for rsig in ref_signatures):
        return False, "reference_clone", ""
    raw_md5 = _file_md5(candidate_path)
    if raw_md5 in seen_md5s and seen_md5s[raw_md5] != int(scene_num):
        return False, "duplicate_md5", ""
    if any(near(sig, msig, threshold=1.4) for other_sc, msig in media_signatures.items() if other_sc != int(scene_num)):
        return False, "duplicate_perceptual", ""

    media_dir = os.path.join(project_path, "media")
    os.makedirs(media_dir, exist_ok=True)
    dest = os.path.join(media_dir, f"escena_{int(scene_num):03d}.png")
    if os.path.isfile(dest) and not replace_sha256:
        cur_sha = sha256(Path(dest).read_bytes()).hexdigest()
        return True, "already_exists", cur_sha
    tmp = os.path.join(media_dir, f".escena_{int(scene_num):03d}-{uuid4().hex[:8]}.tmp.png")
    try:
        _save_as_png(candidate_path, tmp)
        if not os.path.isfile(tmp) or os.path.getsize(tmp) < 128 or not _valid_image(tmp):
            return False, "encode_failed", ""
        out_sha = sha256(Path(tmp).read_bytes()).hexdigest()
        out_md5 = _file_md5(tmp)
        os.replace(tmp, dest)
        seen_md5s[raw_md5] = int(scene_num)
        seen_md5s[out_md5] = int(scene_num)
        media_signatures[int(scene_num)] = image_signature(dest)
        return True, "accepted", out_sha
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


def _reconcile_classic_f13_downloads(project_path, flow_scenes, download_dir, ref_signatures, media_signatures, seen_md5s):
    """Before dispatching anything, recover any valid already-downloaded staging PNGs for this project."""
    import glob as _glob
    slug = _safe_folder(project_path).removeprefix("reinicia_")[:34]
    media_dir = os.path.join(project_path, "media")
    patterns = [os.path.join(download_dir, f"f13c_{slug}*"), os.path.join(download_dir, f"{_safe_folder(project_path)}*")]
    dl_dirs = []
    for pat in patterns:
        for d in sorted(_glob.glob(pat)):
            if os.path.isdir(d) and d not in dl_dirs:
                dl_dirs.append(d)
    recovered = 0
    manifest_updates = {}
    for sc in flow_scenes:
        sc_num = int(sc.get("escena_num", 0))
        if not sc_num or _scene_media_exists(media_dir, sc_num):
            continue
        for d in dl_dirs:
            cand = _find_flow_image(d, sc_num, sc_num)
            if not cand:
                continue
            ok, reason, sha_hex = _validate_and_commit_classic_f13_scene(
                cand, project_path, sc_num, ref_signatures, media_signatures, seen_md5s
            )
            if ok:
                _cleanup_staging_file(cand)
                manifest_updates[sc_num] = {"state": "verified", "sha256": sha_hex, "source_file": cand}
                recovered += 1
                break
            elif reason in ("reference_clone", "duplicate_md5", "duplicate_perceptual", "invalid_aspect_ratio", "invalid_image"):
                q_path = _quarantine_staging_file(cand, sc_num, reason)
                manifest_updates[sc_num] = {"state": "failed", "rejected_reason": reason, "quarantine_path": q_path}
    reconcile_flow_scene_manifest(project_path, flow_scenes, updates=manifest_updates, persist=True)
    return recovered


def _run_f13_via_classic_engine(
    project_path,
    flow_scenes,
    *,
    batch_size=None,
    only_scene_numbers=None,
    progress=None,
    on_job_created=None,
    cancel_check=None,
    f13_authorized=False,
    replace_hashes=None,
):
    """Minimal isolated adapter: F13 supplies prepared scenes; Classic Flow engine executes up to 24 per wave."""
    from continuity_engine import _classify_flow_blocker_text, precheck_flow_bridge_health
    from f13_flow_identity import recover, split_pending
    from media_tools import atomic_write_json

    if not f13_authorized:
        raise RuntimeError("F13 requiere autorización explícita para generar imágenes en Flow.")
    _, download_dir = extension_paths()
    media_dir = os.path.join(project_path, "media")
    os.makedirs(media_dir, exist_ok=True)
    # 1. Reconcile any previous P3.3 or classic staging outputs first (never regenerate valid scenes)
    try:
        recover(project_path, download_dir, only_scene_numbers=only_scene_numbers)
    except Exception:
        pass
    ref_sigs = _collect_reference_signatures()
    media_sigs = _collect_media_signatures(media_dir)
    seen_md5s = _collect_existing_media_hashes(media_dir)
    _reconcile_classic_f13_downloads(project_path, flow_scenes, download_dir, ref_sigs, media_sigs, seen_md5s)

    pending = [
        row for row in flow_scenes
        if not _scene_media_exists(media_dir, int(row["escena_num"]))
        or (replace_hashes and str(row["escena_num"]) in replace_hashes and has_pending_replacement(project_path, {str(row["escena_num"]): replace_hashes.get(str(row["escena_num"]))}))
    ]
    if not pending:
        return [p for row in flow_scenes if (p := _scene_media_exists(media_dir, int(row["escena_num"])))]

    # 2. Check ONLY real provider/bridge health (no false Build-4 / label lockouts)
    health = precheck_flow_bridge_health(project_path, mark_waiting=False, classic_adapter=True)
    if not health.get("ready_to_dispatch") and health.get("code") in ("FLOW_DOWNLOAD_FAILED", "FLOW_AUTOMATON_ERROR") and int(health.get("queued") or 0) == 0:
        reset_res = reset_bridge_stale_error()
        if reset_res.get("cleared"):
            health = precheck_flow_bridge_health(project_path, mark_waiting=False, classic_adapter=True)
    if not health.get("ready_to_dispatch"):
        raise FlowPreDispatchBlocked(health)

    references = _encoded_references(exact_names=True)
    waves = split_pending(pending, batch_size=max(1, min(BATCH_SIZE, int(batch_size or BATCH_SIZE))), provider_limit=_provider_limit())
    ckpt_dir = Path(project_path) / "flow_f13_checkpoints"
    ckpt_dir.mkdir(parents=True, exist_ok=True)

    def _dispatch_classic_wave(chunk, wave_idx, total_waves):
        folder = _f13_classic_folder(project_path)
        scenes_payload = []
        prompts = []
        for scene in chunk:
            prompt = str(scene.get("prompt_imagen_nanobanana", "")).strip()
            if not prompt:
                raise RuntimeError(f"Falta el prompt de Nano Banana para la escena {scene.get('escena_num')}.")
            scenes_payload.append({
                "escena_num": int(scene.get("escena_num", len(scenes_payload) + 1)),
                "personaje_id": str(scene.get("personaje_id") or "EL_HOY").upper(),
                "prompt": prompt,
            })
            prompts.append(prompt)

        payload = {
            "instruction": (
                f"Lote {wave_idx}/{total_waves} ({len(prompts)} escenas) para {os.path.basename(project_path)} "
                "con motor clásico de Google Flow y referencias de personajes."
            ),
            "mode": "imageToImage" if references else "textToImage",
            "aspectRatio": "16:9",
            "outputs": 1,
            "model": "Nano Banana 2.1",
            "quality": "default",
            "delayMin": 0,
            "delayMax": 0,
            "concurrentPrompts": min(_provider_limit(), len(prompts)),
            "burstMode": True,
            "compoundMode": False,
            "folder": folder,
            "project_path": os.path.abspath(project_path),
            "batchIndex": int(wave_idx),
            "batchTotal": int(total_waves),
            "newProjectPerBatch": bool(int(wave_idx) > 1),
            "replaceActive": False,
            "references": references,
            "scenes": scenes_payload,
            "prompts": prompts,
        }
        report_f13_progress(project_path, f"Flow clásico · oleada {wave_idx}/{total_waves} · {len(prompts)} escena(s)")
        resp = requests.post(f"{API}/v1/automaton/run", json=payload, headers=_bridge_headers(), timeout=30)
        resp.raise_for_status()
        data = resp.json()
        if data.get("ok") is not True:
            raise FlowPending("FLOW_BRIDGE_BUSY", str(data.get("error") or "El puente Flow no aceptó la orden."))

        job = {
            "folder": folder,
            "scene_numbers": [s["escena_num"] for s in scenes_payload],
            "queued": len(prompts),
            "batch_index": int(wave_idx),
            "batch_total": int(total_waves),
            "adapter": "classic_minimal",
        }
        if on_job_created:
            on_job_created(job)

        # Collect & verify each scene from Downloads/<folder>/
        output_dir = os.path.join(download_dir, folder)
        numbers = [s["escena_num"] for s in scenes_payload]
        accepted = {}
        rejected = {}
        quarantined = {}
        scene_updates = {n: {"state": "submitted", "folder": folder} for n in numbers}
        reconcile_flow_scene_manifest(project_path, flow_scenes, updates=scene_updates, active_folder=folder, persist=True)
        started_at = last_activity = time.time()
        last_status_at = 0.0
        finished_at = None
        auto_state = {}
        last_sent = -1
        initial_wait = 180
        inactivity_wait = 180
        deadline = started_at + 1800
        wave_error = ""

        def _scan_dir():
            found = False
            dl_files = auto_state.get("downloaded_files") if auto_state.get("folder") == folder else None
            for idx_pos, sc_num in enumerate(numbers, start=1):
                if sc_num in accepted:
                    continue
                cand = _find_flow_image(output_dir, idx_pos, sc_num, downloaded_files=dl_files)
                if not cand:
                    continue
                try:
                    sz1 = os.path.getsize(cand)
                    time.sleep(0.2)
                    if sz1 != os.path.getsize(cand) or sz1 < 128:
                        continue
                except OSError:
                    continue
                ok, reason, sha_hex = _validate_and_commit_classic_f13_scene(
                    cand,
                    project_path,
                    sc_num,
                    ref_sigs,
                    media_sigs,
                    seen_md5s,
                    replace_sha256=(replace_hashes or {}).get(str(sc_num)),
                )
                if ok:
                    accepted[sc_num] = {"sha256": sha_hex, "reason": reason}
                    scene_updates[sc_num] = {"state": "verified", "sha256": sha_hex, "folder": folder}
                    _cleanup_staging_file(cand)
                    found = True
                    report_f13_progress(project_path, f"Flow clásico · escena {sc_num:03d} verificada ({len(accepted)}/{len(numbers)})")
                    if progress:
                        progress(f"🖼️ Flow clásico verificó escena {sc_num:03d} ({len(accepted)}/{len(numbers)}).")
                else:
                    rejected[str(sc_num)] = reason
                    q_path = ""
                    if reason in ("reference_clone", "duplicate_md5", "duplicate_perceptual", "invalid_aspect_ratio", "invalid_image"):
                        q_path = _quarantine_staging_file(cand, sc_num, reason)
                        if q_path:
                            quarantined[str(sc_num)] = q_path
                    scene_updates[sc_num] = {
                        "state": "failed",
                        "rejected_reason": reason,
                        "quarantine_path": q_path,
                        "folder": folder,
                    }
            if found or rejected:
                reconcile_flow_scene_manifest(project_path, flow_scenes, updates=scene_updates, active_folder=folder, persist=True)
            return found

        try:
            while len(accepted) < len(numbers) and time.time() < deadline:
                if cancel_check and cancel_check():
                    raise RuntimeError("Generación de Flow detenida por el usuario.")
                if _scan_dir():
                    last_activity = time.time()
                    finished_at = None
                    if len(accepted) >= len(numbers):
                        break
                now = time.time()
                if now - last_status_at >= 3.0:
                    auto_state = _fetch_automaton_status()
                    last_status_at = now
                    if auto_state.get("folder") == folder:
                        cur_sent = int(auto_state.get("sent", 0) or 0)
                        if cur_sent > last_sent:
                            last_sent = cur_sent
                            last_activity = now
                        st_name = str(auto_state.get("state") or "").lower()
                        err_txt = str(auto_state.get("error") or auto_state.get("detail") or "")
                        cls_code, cls_msg = _classify_flow_blocker_text(err_txt)
                        if cls_code in ("FLOW_CREDITS_EXHAUSTED", "FLOW_CAPTCHA_OR_AUTH_BLOCKED"):
                            _scan_dir()
                            wave_error = cls_msg or err_txt
                            raise FlowPending(cls_code, wave_error)
                        if st_name == "error" and len(accepted) < len(numbers):
                            _scan_dir()
                            wave_error = err_txt or "Error en extensión Google Flow."
                            err_code = cls_code or ("FLOW_DOWNLOAD_FAILED" if "download" in err_txt.lower() or "descarg" in err_txt.lower() or "incompleto" in err_txt.lower() else "FLOW_AUTOMATON_ERROR")
                            raise FlowPending(err_code, wave_error)
                        if st_name in ("cancelled", "stopped") and len(accepted) < len(numbers):
                            _scan_dir()
                            wave_error = "Cola de Google Flow detenida desde la extensión."
                            raise RuntimeError(wave_error)
                        if st_name == "completed":
                            if finished_at is None:
                                finished_at = now
                            elif now - finished_at >= 20:
                                _scan_dir()
                                break
                if not accepted and (now - started_at) >= initial_wait:
                    _scan_dir()
                    break
                if accepted and (now - last_activity) >= inactivity_wait:
                    _scan_dir()
                    break
                time.sleep(2)
            _scan_dir()
        finally:
            # Always persist checkpoint + durable per-scene manifest even on partial failure/interruption!
            dl_files_final = list(auto_state.get("downloaded_files") or []) if auto_state.get("folder") == folder else []
            for sc_num in numbers:
                if sc_num not in accepted and str(sc_num) not in rejected:
                    scene_updates[sc_num] = {
                        "state": "download_interrupted" if ("download" in wave_error.lower() or "descarg" in wave_error.lower()) else "uncertain",
                        "interrupt_reason": wave_error[:180],
                        "folder": folder,
                    }
            ckpt_doc = {
                "folder": folder,
                "adapter": "classic_minimal",
                "scene_numbers": numbers,
                "requests": {
                    str(s["escena_num"]): {
                        "request_id": f"{folder}:sc{int(s['escena_num']):03d}",
                        "replace_sha256": (replace_hashes or {}).get(str(s["escena_num"])),
                    }
                    for s in scenes_payload
                },
                "accepted": {
                    str(k): {"request_id": f"{folder}:sc{int(k):03d}", "sha256": v["sha256"]}
                    for k, v in accepted.items()
                },
                "rejected": rejected,
                "quarantined": quarantined,
                "downloaded_files": dl_files_final,
                "error": wave_error,
                "status": "finished" if len(accepted) == len(numbers) else "partial",
                "updated_at": datetime.now().isoformat(timespec="seconds"),
            }
            atomic_write_json(str(ckpt_dir / f"{folder}.json"), ckpt_doc)
            reconcile_flow_scene_manifest(project_path, flow_scenes, updates=scene_updates, active_folder=folder, persist=True)
            _cleanup_downloads_dir(output_dir, remove_all=False)
        return accepted, rejected

    from f13_retry_policy import MAX_TECHNICAL_RETRIES, single_flight

    with single_flight(f"flow_wave:{os.path.normcase(os.path.abspath(project_path))}") as acquired:
        if not acquired:
            raise FlowPending("FLOW_BRIDGE_BUSY", "Ya existe una recuperación activa de Google Flow para este expediente.")
        for w_idx, chunk in enumerate(waves, start=1):
            if cancel_check and cancel_check():
                raise RuntimeError("Generación de Flow detenida por el usuario.")
            accepted, rejected = {}, {}
            last_wave_err = None
            active_chunk = [row for row in chunk if not _scene_media_exists(media_dir, int(row["escena_num"]))]
            if not active_chunk:
                continue
            for retry_idx, delay_s in enumerate(FLOW_RETRY_DELAYS):
                if delay_s:
                    # Before every retry, reconcile disk/downloads first so existing images are never duplicated
                    _reconcile_classic_f13_downloads(project_path, flow_scenes, download_dir, ref_sigs, media_sigs, seen_md5s)
                    active_chunk = [row for row in active_chunk if not _scene_media_exists(media_dir, int(row["escena_num"]))]
                    if not active_chunk:
                        last_wave_err = None
                        break
                    report_f13_progress(
                        project_path,
                        f"Flow clásico · reintento técnico {retry_idx}/{MAX_TECHNICAL_RETRIES} en {delay_s} s ({len(active_chunk)} escena(s) pendientes)",
                    )
                    time.sleep(delay_s)
                try:
                    accepted, rejected = _dispatch_classic_wave(active_chunk, w_idx, len(waves))
                    last_wave_err = None
                    break
                except FlowPending as exc:
                    last_wave_err = exc
                    if exc.code in ("FLOW_CREDITS_EXHAUSTED", "FLOW_CAPTCHA_OR_AUTH_BLOCKED"):
                        raise
                    st_now = _fetch_automaton_status()
                    confirmed_now = int(st_now.get("confirmed", 0) or 0)
                    downloaded_now = int(st_now.get("downloaded", 0) or 0)
                    # Pre-submit retry (10,15,20,25,30s) ONLY if 0 prompts were confirmed/submitted (prevents duplicate generations!)
                    if confirmed_now > 0 or downloaded_now > 0 or retry_idx == len(FLOW_RETRY_DELAYS) - 1:
                        raise
            if last_wave_err is not None:
                raise last_wave_err
            missing = [row for row in active_chunk if int(row["escena_num"]) not in accepted and not _scene_media_exists(media_dir, int(row["escena_num"]))]
            if missing and len(accepted) > 0:
                # Grouped follow-up wave for ALL truly missing scenes together (never 1-by-1 when multiple remain!)
                _dispatch_classic_wave(missing, w_idx, len(waves))

    final_paths = [p for row in flow_scenes if (p := _scene_media_exists(media_dir, int(row["escena_num"])))]
    still_missing = [int(row["escena_num"]) for row in pending if not _scene_media_exists(media_dir, int(row["escena_num"]))]
    if still_missing:
        raise FlowPending(
            "FLOW_AWAITING_RESULT",
            f"Google Flow dejó {len(still_missing)} escena(s) pendiente(s) tras el lote clásico: {still_missing}.",
        )
    return final_paths


def _provider_limit():
    try:
        return min(23, max(1, int(os.getenv("F13_FLOW_PROVIDER_CONCURRENCY", "23"))))
    except ValueError:
        return 23


def _config():
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def extension_paths():
    cfg = _config()
    ext_dir = os.path.expandvars(str(cfg.get("flow_extension_dir", "")).strip())
    download_dir = os.path.expandvars(str(cfg.get("flow_download_dir", "")).strip())
    if not ext_dir:
        ext_dir = os.path.join(os.environ.get("USERPROFILE", os.path.expanduser("~")), "OneDrive", "Desktop", "veo-automation-extension")
    if not download_dir:
        download_dir = os.path.join(os.environ.get("USERPROFILE", os.path.expanduser("~")), "Downloads")
    return os.path.abspath(ext_dir), os.path.abspath(download_dir)


def _status_request(timeout=1.5):
    response = requests.get(f"{API}/v1/automaton/status", headers=_bridge_headers(), timeout=timeout)
    response.raise_for_status()
    data = response.json()
    if data.get("ok") is not True or "queued" not in data:
        raise RuntimeError("El puerto 5050 responde, pero no parece ser el puente de Veo Automation.")
    return data


def get_status():
    ext_dir, download_dir = extension_paths()
    result = {
        "connected": False,
        "server_running": False,
        "extension_dir_exists": os.path.isdir(ext_dir),
        "server_script_exists": os.path.isfile(os.path.join(ext_dir, "servidor_ia_flow.py")),
        "download_dir_exists": os.path.isdir(download_dir),
        "extension_dir": ext_dir,
        "download_dir": download_dir,
        "api_url": API,
    }
    try:
        data = _status_request()
        result.update({
            "server_running": True,
            "connected": bool(data.get("bridge_connected", False)),
            "f13_identity_protocol": data.get("f13_identity_protocol"),
            "f13_recovery_protocol": data.get("f13_recovery_protocol"),
            "f13_scene_build": data.get("f13_scene_build"),
            "queued": int(data.get("queued", 0)),
            "automaton": data.get("automaton", {}),
        })
    except (requests.RequestException, ValueError, RuntimeError) as exc:
        result["error"] = str(exc)
    return result


def ensure_bridge(wait_seconds=12):
    ext_dir, _ = extension_paths()
    script = os.path.join(ext_dir, "servidor_ia_flow.py")
    if not os.path.isdir(ext_dir) or not os.path.isfile(script):
        raise RuntimeError(
            "No encuentro servidor_ia_flow.py en la carpeta configurada de la extensión. "
            f"Revisá esta ruta en config.json: {ext_dir}"
        )
    try:
        return _status_request()
    except requests.ConnectionError:
        pass
    except requests.RequestException as exc:
        raise RuntimeError(f"No pude consultar el puente local de la extensión: {exc}") from exc

    flags = 0
    if os.name == "nt":
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    env = os.environ.copy()
    env.setdefault("YT_FABRICA_DIR", D)
    env.setdefault("F13_OBSERVE_ONLY", "1")
    env.setdefault("F13_NO_AUTO_LAUNCH_CHROME", "1")
    env.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    if not env.get("REINICIA_STUDIO_TOKEN"):
        token_file = os.path.join(D, "work", ".studio_local_token")
        try:
            with open(token_file, encoding="utf-8") as tf:
                tok = tf.read().strip()
            if len(tok) >= 32:
                env["REINICIA_STUDIO_TOKEN"] = tok
        except OSError:
            pass
    try:
        subprocess.Popen(
            [sys.executable, "-B", "-u", script],
            cwd=ext_dir,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
            creationflags=flags,
        )
    except OSError as exc:
        raise RuntimeError(f"No pude iniciar el puente de la extensión desde {script}: {exc}") from exc

    deadline = time.time() + max(1, int(wait_seconds))
    last_error = None
    while time.time() < deadline:
        try:
            return _status_request(timeout=1)
        except requests.RequestException as exc:
            last_error = exc
            time.sleep(0.4)
    raise RuntimeError(f"El servidor de la extensión no abrió en {API}. {last_error or ''}".strip())


def _safe_folder(project_path):
    """Devuelve UNA única carpeta estable por proyecto en Descargas (sin duplicar por lote ni timestamp)."""
    slug = re.sub(r"[^A-Za-z0-9_-]+", "_", os.path.basename(os.path.abspath(project_path))).strip("_")[:56]
    return f"reinicia_{slug or 'proyecto'}"


def _cleanup_staging_file(path):
    """Elimina un archivo ya copiado/verificado de la carpeta temporal en Descargas."""
    if not path or not os.path.isfile(path):
        return
    for attempt in range(4):
        try:
            os.remove(path)
            return
        except PermissionError:
            time.sleep(0.05 * (attempt + 1))
        except OSError:
            return


def _cleanup_downloads_dir(dir_path, remove_all=False):
    """Limpia la carpeta temporal de Descargas cuando ya se copiaron las imágenes al proyecto."""
    if not dir_path or not os.path.isdir(dir_path):
        return
    try:
        if remove_all:
            shutil.rmtree(dir_path, ignore_errors=True)
        elif not os.listdir(dir_path):
            os.rmdir(dir_path)
    except OSError:
        pass


def _encoded_references(*, exact_names=False):
    import base64
    from hashlib import sha256
    from io import BytesIO
    from PIL import Image, ImageOps
    import reference_assets

    encoded = {}
    for ref in reference_assets.list_references():
        if not ref.get("exists"):
            continue
        role = str(ref.get("role", "")).strip()
        if not role:
            continue
        try:
            raw = reference_assets.read_reference_bytes(ref)
            with Image.open(BytesIO(raw)) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
                im.thumbnail((1024, 1024))
                buf = BytesIO()
                im.save(buf, format="JPEG", quality=85, optimize=True)
                b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            encoded[role] = {
                "base64": f"data:image/jpeg;base64,{b64}",
                "name": (f"{role.lower()}_{sha256(buf.getvalue()).hexdigest()[:20]}.jpg"
                         if exact_names else f"{role.lower()}.jpg"),
                "label": str(ref.get("label") or role),
            }
        except Exception as exc:
            raise RuntimeError(f"No pude preparar la referencia {role}: {exc}") from exc
    return encoded


BATCH_SIZE = 23


class FlowPreDispatchBlocked(RuntimeError):
    """A bridge health check failed before this batch could be dispatched."""

    def __init__(self, health):
        super().__init__(health["human_action"])
        self.code = health["code"]


class FlowPending(RuntimeError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


from f13_retry_policy import TECHNICAL_RETRY_SCHEDULE_SEC as _GLOBAL_RETRY_SCHEDULE

FLOW_RECONCILE_CODES = frozenset(("FLOW_AWAITING_RESULT", "FLOW_DOWNLOAD_PENDING", "FLOW_VERIFICATION_PENDING"))
FLOW_RECOVERABLE_DOWNLOAD_CODES = frozenset(("FLOW_DOWNLOAD_FAILED", "FLOW_AUTOMATON_ERROR"))
FLOW_RETRY_DELAYS = _GLOBAL_RETRY_SCHEDULE
FLOW_PROGRESS_FILE = "flow_f13_status.json"


def report_f13_progress(project_path, message):
    from media_tools import atomic_write_json
    atomic_write_json(os.path.join(project_path, FLOW_PROGRESS_FILE),
                      {"message": message, "updated_at": time.time()})


def ensure_f13_connection(project_path):
    from continuity_engine import precheck_flow_bridge_health

    opened = False
    for attempt, delay in enumerate(FLOW_RETRY_DELAYS, 1):
        if delay:
            report_f13_progress(project_path, f"Conexión con Chrome · intento {attempt}/3 en {delay} s · {health['human_action']}")
            time.sleep(delay)
        health = precheck_flow_bridge_health(project_path)
        if health["code"] == "FLOW_BRIDGE_OFFLINE":
            try:
                ensure_bridge()
                health = precheck_flow_bridge_health(project_path)
            except (OSError, RuntimeError) as exc:
                health["human_action"] = str(exc)
        if health["code"] not in ("FLOW_BRIDGE_OFFLINE", "FLOW_EXTENSION_DISCONNECTED"):
            break
        if (
            health["code"] == "FLOW_EXTENSION_DISCONNECTED"
            and not opened
            and os.getenv("F13_NO_AUTO_LAUNCH_CHROME") != "1"
            and "unittest" not in sys.modules
            and "pytest" not in sys.modules
        ):
            candidates = [Path(os.environ.get(key, "")) / "Google/Chrome/Application/chrome.exe"
                          for key in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
            chrome = next((str(path) for path in candidates if path.is_file()), None)
            if chrome:
                try:
                    subprocess.Popen([chrome, "--profile-directory=Default", "https://flow.google.com/"], close_fds=True)
                    opened = True
                except OSError as exc:
                    health["human_action"] = str(exc)
    report_f13_progress(project_path, health.get("human_action") or "Puente y extensión conectados")
    return health


def queue_image_prompts(
    project_path,
    scenes,
    only_scene_numbers=None,
    batch_index=1,
    batch_total=1,
    folder_override=None,
    replace_active=False,
    allow_f13_replacement=False,
    f13_authorized=False,
):
    flow_scenes = [s for s in scenes if str(s.get("recurso_visual", "FLOW_IMAGE")).upper() == "FLOW_IMAGE"]
    if only_scene_numbers is not None:
        wanted = {int(n) for n in only_scene_numbers}
        flow_scenes = [s for s in flow_scenes if int(s.get("escena_num", 0)) in wanted]
    if not flow_scenes:
        return {"folder": "", "scene_numbers": [], "queued": 0}
    if len(flow_scenes) > 480:
        raise RuntimeError("La extensión admite hasta 480 escenas por video para mantener el lote controlable.")
    strict = _f13(project_path)
    if strict and not f13_authorized:
        raise RuntimeError("F13 requiere autorización explícita para generar imágenes en Flow.")
    if strict and len(flow_scenes) > BATCH_SIZE:
        raise RuntimeError(f"F13 admite hasta {BATCH_SIZE} escenas por tanda.")
    if strict:
        from f13_flow_identity import prepare
        from continuity_engine import precheck_flow_bridge_health

        health = precheck_flow_bridge_health(project_path, mark_waiting=False)
        if not health["ready_to_dispatch"]:
            raise FlowPreDispatchBlocked(health)
    else:
        ensure_bridge()
    folder = str(folder_override or _safe_folder(project_path))
    scenes_payload = []
    prompts = []
    for scene in flow_scenes:
        prompt = str(scene.get("prompt_imagen_nanobanana", "")).strip()
        if not prompt:
            raise RuntimeError(f"Falta el prompt de Nano Banana para la escena {scene.get('escena_num')}.")
        scenes_payload.append({
            "escena_num": int(scene.get("escena_num", len(scenes_payload) + 1)),
            "personaje_id": str(scene.get("personaje_id") or "EL_HOY").upper(),
            "prompt": prompt,
        })
        prompts.append(prompt)
    job = None
    if strict:
        from f13_flow_identity import pending_batches, atomic_write_json, trace
        checkpoints = Path(project_path) / "flow_f13_checkpoints"
        if next(pending_batches(project_path, (row["escena_num"] for row in scenes_payload)), None):
            raise FlowPending("FLOW_AWAITING_RESULT", "Existe una solicitud Flow sin resultado verificado para estas escenas.")
    references = _encoded_references(exact_names=True) if strict else _encoded_references()
    if strict:
        job = prepare(project_path, scenes_payload, allow_replacement=allow_f13_replacement)
        folder = job["folder"]
        for row in scenes_payload:
            token = job["requests"][str(row["escena_num"])]["request_id"]
            row["prompt"] = f"[{token}] Identificador de solicitud. No dibujar ni escribir el identificador. {row['prompt']}"
        prompts = [row["prompt"] for row in scenes_payload]
    instruction = (
        f"Lote {batch_index}/{batch_total} ({len(prompts)} escenas) para {os.path.basename(project_path)} "
        "con carga automática de referencias en Google Flow."
    )
    if job:
        job["status"] = "dispatching"
        atomic_write_json(str(checkpoints / (folder + ".json")), job)
        trace(folder, "python", ", ".join(v["request_id"] for v in job["requests"].values()))
    payload = {
                "instruction": instruction,
                "mode": "imageToImage" if references else "textToImage",
                "aspectRatio": "16:9",
                "outputs": 1,
                "model": "Nano Banana 2.1",
                "quality": "default",
                "delayMin": 0,
                "delayMax": 0,
                "concurrentPrompts": min(_provider_limit() if strict else BATCH_SIZE, len(prompts)),
                "burstMode": True,
                "compoundMode": not strict,
                "folder": folder,
                "project_path": os.path.abspath(project_path),
                "batchIndex": int(batch_index),
                "batchTotal": int(batch_total),
                "newProjectPerBatch": bool(int(batch_index) > 1),
                "replaceActive": bool(replace_active and not strict),
                "references": references,
                "scenes": scenes_payload,
                "prompts": prompts,
    }
    delays = FLOW_RETRY_DELAYS if strict else (0,)
    for attempt, delay in enumerate(delays, 1):
        if delay:
            report_f13_progress(project_path, f"Envío al puente · intento {attempt}/3 en {delay} s · conexión sin establecer")
            time.sleep(delay)
        try:
            response = requests.post(f"{API}/v1/automaton/run", json=payload, headers=_bridge_headers(), timeout=30)
            response.raise_for_status()
            data = response.json()
            break
        except (requests.RequestException, ValueError) as exc:
            if not strict:
                raise RuntimeError(f"No pude enviar las escenas a la extensión: {exc}") from exc
            from f13_flow_identity import bridge_receipt
            receipt = bridge_receipt(folder)
            if receipt:
                data = {"ok": True}
                break
            # A lost response is ambiguous. Only retry a connection timeout before establishment.
            if not isinstance(exc, requests.ConnectTimeout) or attempt == len(delays):
                if isinstance(exc, requests.ConnectTimeout):
                    job["status"] = "prepared"
                    atomic_write_json(str(checkpoints / (folder + ".json")), job)
                    raise FlowPending("FLOW_SAFE_RETRIES_EXHAUSTED", "El puente no aceptó la conexión tras tres intentos.") from exc
                raise FlowPending("FLOW_AWAITING_RESULT", "No pude confirmar el envío al puente. Se conserva el identificador para reconciliar.") from exc
    if data.get("ok") is not True:
        if strict:
            from f13_flow_identity import bridge_receipt
            if bridge_receipt(folder).get("state") == "not_submitted":
                raise FlowPending("FLOW_BRIDGE_BUSY", str(data.get("error") or "El puente Flow está ocupado."))
            raise FlowPending("FLOW_AWAITING_RESULT", str(data.get("error") or "La aceptación del lote no quedó verificada."))
        raise RuntimeError(str(data.get("error") or "La extensión no aceptó la orden."))
    if job:
        from f13_flow_identity import atomic_write_json
        job["status"] = "queued"
        atomic_write_json(os.path.join(project_path, "flow_f13_checkpoints", folder + ".json"), job)
    return {
        "folder": folder,
        "scene_numbers": [int(s["escena_num"]) for s in scenes_payload],
        "queued": len(prompts),
        "batch_index": int(batch_index),
        "batch_total": int(batch_total),
    }


def _file_md5(path):
    import hashlib
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _collect_existing_media_hashes(media_dir, exclude_scene_num=None):
    """Map MD5 content hashes of already-saved scene images in media/ to prevent cross-batch clones."""
    hashes = {}
    if not media_dir or not os.path.isdir(media_dir):
        return hashes
    for fname in os.listdir(media_dir):
        m = re.match(r"^escena_0*(\d+)\.(?:png|jpg|jpeg|webp)$", fname, re.I)
        if not m:
            continue
        sc_n = int(m.group(1))
        if exclude_scene_num is not None and sc_n == int(exclude_scene_num):
            continue
        fp = os.path.join(media_dir, fname)
        try:
            if os.path.isfile(fp) and os.path.getsize(fp) >= 128:
                hashes[_file_md5(fp)] = sc_n
        except OSError:
            pass
    return hashes


def _valid_image(path):
    try:
        with Image.open(path) as img:
            img.verify()
        return True
    except Exception:
        return False


def _find_flow_image(output_dir, index, scene_num, downloaded_files=None):
    import glob
    import re

    valid_exts = {".png", ".jpg", ".jpeg", ".jfif", ".webp"}
    for fpath in downloaded_files or ():
        if not fpath or not os.path.isfile(fpath):
            continue
        base = os.path.basename(fpath)
        ext = os.path.splitext(base)[1].lower()
        if ext in valid_exts and re.match(rf"^(?:escena_0*{scene_num}\b|{scene_num}_|{scene_num:03d}[_.])", base, re.IGNORECASE):
            return fpath

    patterns = [
        os.path.join(output_dir, f"{scene_num}_*.*"),
        os.path.join(output_dir, f"{scene_num:03d}_*.*"),
        os.path.join(output_dir, f"{scene_num:03d}.*"),
        os.path.join(output_dir, f"escena_{scene_num:03d}.*"),
        *([os.path.join(output_dir, f"{index:03d}.*")] if int(index) == int(scene_num) else []),
    ]
    for pattern in patterns:
        for cand in sorted(glob.glob(pattern)):
            if not os.path.isfile(cand):
                continue
            ext = os.path.splitext(cand)[1].lower()
            if ext in valid_exts:
                return cand
    return None


def _save_as_png(source_path, destination_path):
    from PIL import Image

    try:
        with Image.open(source_path) as im:
            im.convert("RGB").save(destination_path, format="PNG", optimize=True)
    except Exception:
        shutil.copy2(source_path, destination_path)


def _fetch_automaton_status():
    try:
        resp = requests.get(f"{API}/v1/automaton/status", headers=_bridge_headers(), timeout=2)
        if resp.ok:
            return resp.json().get("automaton") or {}
    except (requests.RequestException, ValueError):
        pass
    return {}


def request_reconciliation(job):
    numbers = [n for n in job["scene_numbers"] if str(n) not in job.get("accepted", {})]
    if not numbers:
        return False
    try:
        response = requests.post(f"{API}/v1/automaton/reconcile", timeout=3,
                                 headers=_bridge_headers(),
                                 json={"folder": job["folder"], "sceneNumbers": numbers})
        return response.ok and response.json().get("ok") is True
    except (requests.RequestException, ValueError):
        return False


def collect_generated_images(
    project_path,
    job,
    progress=None,
    timeout_seconds=7200,
    initial_wait_seconds=180,
    inactivity_timeout_seconds=180,
    allow_partial_on_complete=False,
    cancel_check=None,
    signature_cache=None,
    reconciling=False,
):
    numbers = list(job.get("scene_numbers", []))
    if not numbers:
        return []
    if not os.path.isdir(project_path):
        raise RuntimeError("La carpeta del proyecto ya no existe (borrada).")
    if cancel_check and cancel_check():
        raise RuntimeError("Proceso detenido por el usuario.")
    _, download_dir = extension_paths()
    job_folder = str(job["folder"])
    from f13_flow_identity import FOLDER
    if FOLDER.fullmatch(job_folder):
        from f13_flow_identity import BatchCollector, bridge_receipt, reconciled_scene_numbers
        collector = BatchCollector(project_path, download_dir, job, signature_cache=signature_cache)

        def unresolved_result(error):
            if collector.rejects:
                return FlowPending("FLOW_VERIFICATION_PENDING", "Flow entregó un archivo que sigue sin verificación. Checkpoint conservado.")
            remaining = set(numbers) - {int(n) for n in collector.batch["accepted"]}
            if remaining & reconciled_scene_numbers(job_folder):
                return FlowPending("FLOW_DOWNLOAD_PENDING", "Chrome encontró el resultado de Flow. Falta descargarlo y verificarlo.")
            return FlowPending("FLOW_AWAITING_RESULT", error)

        started = last_progress = time.monotonic()
        latest_count = -1
        while time.monotonic() - started < timeout_seconds:
            if cancel_check and cancel_check():
                raise RuntimeError("Descarga Flow detenida por el usuario.")
            paths = collector.scan()
            if len(paths) > latest_count:
                latest_count = len(paths)
                last_progress = time.monotonic()
                if progress:
                    progress(f"Flow verificó {len(paths)}/{len(numbers)} escenas.")
            current = _fetch_automaton_status()
            receipt = bridge_receipt(job_folder)
            if receipt.get("state") == "not_submitted":
                from continuity_engine import _classify_flow_blocker_text
                error = receipt.get("error") or "El lote no llegó a enviarse a Flow."
                code, _ = _classify_flow_blocker_text(error)
                raise FlowPending(code or "FLOW_NOT_SUBMITTED", error)
            terminal = receipt.get("state") == "awaiting_result" or (
                current.get("folder") == job_folder and current.get("state") in ("completed", "error", "cancelled", "stopped")
            )
            if len(paths) == len(numbers) or (terminal and not reconciling):
                paths = collector.finish_poll(len(numbers))
                if len(paths) != len(numbers):
                    from continuity_engine import _classify_flow_blocker_text
                    error = receipt.get("error") or (current.get("error") if current.get("folder") == job_folder else "")
                    error = error or "Flow todavía no entregó recibos verificables."
                    code, _ = _classify_flow_blocker_text(error)
                    if code:
                        raise FlowPending(code, error)
                    before_submit = set(receipt.get("not_submitted_scenes") or [])
                    remaining = set(numbers) - {int(n) for n in collector.batch["accepted"]}
                    if remaining and remaining <= before_submit:
                        raise FlowPending("FLOW_SAFE_RETRIES_EXHAUSTED", f"Fallo confirmado antes del envío tras tres intentos: {error}")
                    raise unresolved_result(error)
                return paths
            elapsed = time.monotonic() - last_progress
            if (not paths and initial_wait_seconds and elapsed >= initial_wait_seconds) or (
                    paths and inactivity_timeout_seconds and elapsed >= inactivity_timeout_seconds):
                break
            time.sleep(2)
        raise unresolved_result("Flow F13 sigue pendiente de verificación. Checkpoint conservado.")
    output_dir = os.path.join(download_dir, job_folder)
    media_dir = os.path.join(project_path, "media")
    os.makedirs(media_dir, exist_ok=True)
    expected = {index: int(scene_num) for index, scene_num in enumerate(numbers, start=1)}
    copied = set()
    seen_media_hashes = _collect_existing_media_hashes(media_dir)
    requeued_once = False
    last_message_at = 0.0
    last_status_at = 0.0
    last_activity_at = time.time()
    last_sent = -1
    finished_at = None
    auto_state = {}
    started_at = last_activity_at
    deadline = started_at + max(60, int(timeout_seconds))

    def _scan_batch():
        if not os.path.isdir(project_path):
            raise RuntimeError("La carpeta del proyecto fue eliminada durante la descarga.")
        found_new = False
        for index, scene_num in expected.items():
            if index in copied:
                continue
            destination = os.path.join(media_dir, f"escena_{scene_num:03d}.png")
            if os.path.isfile(destination):
                try:
                    if os.path.getsize(destination) >= 128 and _valid_image(destination):
                        seen_media_hashes[_file_md5(destination)] = scene_num
                        copied.add(index)
                        found_new = True
                        if progress:
                            progress(f"🖼️ Flow descargó escena {scene_num:03d} ({len(copied)}/{len(expected)} del lote).")
                        continue
                except OSError:
                    pass
            dl_files = auto_state.get("downloaded_files") if auto_state.get("folder") == job_folder else None
            candidate = _find_flow_image(output_dir, index, scene_num, downloaded_files=dl_files)
            if not candidate:
                continue
            try:
                first_size = os.path.getsize(candidate)
                time.sleep(0.25)
                if first_size != os.path.getsize(candidate) or first_size < 128:
                    continue
            except OSError:
                continue
            if not _valid_image(candidate):
                continue
            # Anti-clone guard: reject if Flow gallery re-downloaded an exact byte clone of an earlier scene
            cand_raw_hash = _file_md5(candidate)
            if cand_raw_hash in seen_media_hashes and seen_media_hashes[cand_raw_hash] != scene_num:
                if progress:
                    progress(
                        f"⚠️ Escena {scene_num:03d} devolvió un duplicado exacto de escena {seen_media_hashes[cand_raw_hash]:03d}; descartado para reintentar."
                    )
                try:
                    if os.path.commonpath([os.path.realpath(output_dir), os.path.realpath(candidate)]) == os.path.realpath(output_dir):
                        _cleanup_staging_file(candidate)
                except ValueError:
                    pass
                continue
            _save_as_png(candidate, destination)
            if os.path.isfile(destination) and os.path.getsize(destination) >= 128 and _valid_image(destination):
                dest_hash = _file_md5(destination)
                if dest_hash in seen_media_hashes and seen_media_hashes[dest_hash] != scene_num:
                    try:
                        os.remove(destination)
                    except OSError:
                        pass
                    try:
                        if os.path.commonpath([os.path.realpath(output_dir), os.path.realpath(candidate)]) == os.path.realpath(output_dir):
                            _cleanup_staging_file(candidate)
                    except ValueError:
                        pass
                    continue
                seen_media_hashes[dest_hash] = scene_num
                seen_media_hashes[cand_raw_hash] = scene_num
                # Remove temporary copy from Downloads once verified in videos/<project>/media/
                try:
                    if os.path.commonpath([os.path.realpath(output_dir), os.path.realpath(candidate)]) == os.path.realpath(output_dir):
                        _cleanup_staging_file(candidate)
                except ValueError:
                    pass
            copied.add(index)
            found_new = True
            if progress:
                progress(f"🖼️ Flow descargó escena {scene_num:03d} ({len(copied)}/{len(expected)} del lote).")
        return found_new

    while len(copied) < len(expected) and time.time() < deadline:
        if not os.path.isdir(project_path):
            raise RuntimeError("La carpeta del proyecto fue eliminada; descarga cancelada.")
        if cancel_check and cancel_check():
            raise RuntimeError("Descarga Flow detenida por el usuario.")
        if _scan_batch():
            last_activity_at = time.time()
            finished_at = None
            if len(copied) >= len(expected):
                break
        now = time.time()
        if now - last_status_at >= 3:
            auto_state = _fetch_automaton_status()
            last_status_at = now
            same_folder = auto_state.get("folder") == job_folder
            if same_folder:
                cur_sent = int(auto_state.get("sent", 0) or 0)
                if cur_sent > last_sent:
                    last_sent = cur_sent
                    last_activity_at = now
                if (
                    not copied
                    and not requeued_once
                    and (now - started_at) >= 15
                    and auto_state.get("state") == "queued"
                    and cur_sent == 0
                ):
                    try:
                        full_st = _status_request(timeout=2)
                        if int(full_st.get("queued", 0)) == 0:
                            requests.post(f"{API}/v1/automaton/requeue", headers=_bridge_headers(), timeout=3)
                            requeued_once = True
                    except (requests.RequestException, ValueError, RuntimeError):
                        pass
                if auto_state.get("state") == "error" and len(copied) < len(expected):
                    err_msg = auto_state.get("error") or auto_state.get("detail") or "Error desconocido en la extensión."
                    raise RuntimeError(f"La extensión reportó un error en Google Flow: {err_msg}")
                if auto_state.get("state") in ("cancelled", "stopped") and len(copied) < len(expected):
                    _scan_batch()
                    raise RuntimeError("Cola de Google Flow detenida desde el panel/extensión.")
                if auto_state.get("state") == "completed":
                    if finished_at is None:
                        finished_at = now
                    elif now - finished_at >= 25:
                        _scan_batch()
                        break
        if not copied and initial_wait_seconds and (now - started_at) >= initial_wait_seconds:
            detail = f" Estado extensión: {auto_state.get('state')} ({auto_state.get('detail', '')})." if auto_state else ""
            raise TimeoutError(
                f"No apareció ninguna imagen de Flow en {output_dir} después de {initial_wait_seconds}s.{detail} "
                "(verificá que la extensión esté activa en Chrome y con sesión iniciada en Google Flow)."
            )
        if copied and inactivity_timeout_seconds and (now - last_activity_at) >= inactivity_timeout_seconds:
            raise TimeoutError(
                f"Flow dejó de entregar nuevas imágenes tras {inactivity_timeout_seconds}s en {output_dir} "
                f"({len(copied)}/{len(expected)} listas)."
            )
        if progress and now - last_message_at >= 45 and len(copied) < len(expected):
            extra = f" · {auto_state.get('detail')}" if auto_state.get("detail") else ""
            progress(f"⏳ Esperando lote Flow: {len(copied)}/{len(expected)}{extra}.")
            last_message_at = now
        time.sleep(2)

    if len(copied) != len(expected) and not allow_partial_on_complete:
        missing = [str(expected[i]) for i in expected if i not in copied]
        raise RuntimeError(
            f"Flow no descargó todas las imágenes tras la espera. Faltan las escenas {', '.join(missing[:12])}. "
            f"Revisá la pestaña de Flow y la carpeta {output_dir}; después podés volver a renderizar desde el panel."
        )
    return [
        os.path.join(media_dir, f"escena_{int(num):03d}.png")
        for num in numbers
        if os.path.isfile(os.path.join(media_dir, f"escena_{int(num):03d}.png"))
    ]


def _scene_media_exists(media_dir, scene_num):
    for prefix in (f"escena_{int(scene_num):03d}", f"escena_{int(scene_num):02d}"):
        for ext in ("png", "jpg", "jpeg", "webp", "mp4"):
            cand = os.path.join(media_dir, f"{prefix}.{ext}")
            if os.path.isfile(cand) and os.path.getsize(cand) >= 128:
                if ext == "mp4" or _valid_image(cand):
                    return cand
    return None


def has_pending_replacement(project_path, replace_hashes):
    from artifact_integrity import sha256_file
    from f13_flow_identity import read

    for number, previous_hash in (replace_hashes or {}).items():
        if previous_hash:
            path = Path(project_path) / "media" / f"escena_{int(number):03d}.png"
            if not path.is_file():
                return True
            current = sha256_file(str(path))
            if current == previous_hash:
                return True
            for pat in ("f13id-*.json", "f13c_*.json"):
                for checkpoint in (Path(project_path) / "flow_f13_checkpoints").glob(pat):
                    receipt = read(checkpoint)
                    request = (receipt.get("requests") or {}).get(number) or {}
                    accepted = (receipt.get("accepted") or {}).get(number) or {}
                    if (receipt.get("folder") == checkpoint.stem and request.get("replace_sha256") == previous_hash
                            and accepted.get("request_id") == request.get("request_id") and accepted.get("sha256") == current):
                        break
                else:
                    continue
                break
            else:
                return True
    return False


def producir_imagenes_por_lotes(
    project_path,
    scenes,
    batch_size=BATCH_SIZE,
    only_scene_numbers=None,
    progress=None,
    on_job_created=None,
    cancel_check=None,
    f13_authorized=False,
    replace_hashes=None,
    max_retries=5,
):
    if not os.path.isdir(project_path):
        raise RuntimeError("La carpeta del proyecto no existe.")
    if cancel_check and cancel_check():
        raise RuntimeError("Proceso detenido por el usuario.")
    flow_scenes = [s for s in scenes if str(s.get("recurso_visual", "FLOW_IMAGE")).upper() == "FLOW_IMAGE"]
    if only_scene_numbers is not None:
        wanted = {int(n) for n in only_scene_numbers}
        flow_scenes = [s for s in flow_scenes if int(s.get("escena_num", 0)) in wanted]
    if not flow_scenes:
        return []

    if _f13(project_path):
        if _f13_classic_adapter_enabled():
            return _run_f13_via_classic_engine(
                project_path,
                flow_scenes,
                batch_size=batch_size,
                only_scene_numbers=only_scene_numbers,
                progress=progress,
                on_job_created=on_job_created,
                cancel_check=cancel_check,
                f13_authorized=f13_authorized,
                replace_hashes=replace_hashes,
            )
        from f13_flow_identity import pending_batches, reconciled_scene_numbers, recover, split_pending, unresolved_scene_numbers
        _, downloads = extension_paths()
        recover(project_path, downloads, only_scene_numbers=only_scene_numbers)
        media_dir = os.path.join(project_path, "media")
        pending = [row for row in flow_scenes if not _scene_media_exists(media_dir, int(row["escena_num"]))
                   or has_pending_replacement(project_path, {str(row["escena_num"]): (replace_hashes or {}).get(str(row["escena_num"]))})]
        if replace_hashes:
            from artifact_integrity import sha256_file

            for row in pending:
                number = str(row["escena_num"])
                previous = replace_hashes.get(number)
                path = Path(media_dir) / f"escena_{int(number):03d}.png"
                if previous and (not path.is_file() or sha256_file(str(path)) != previous):
                    raise RuntimeError(f"Escena {number} cambió sin recibo verificado de Flow.")
        if pending and not f13_authorized:
            raise RuntimeError("Las escenas recuperables se verificaron. La generación restante requiere autorización.")
        unresolved = list(pending_batches(project_path, (row["escena_num"] for row in pending)))
        blocked = unresolved_scene_numbers(unresolved)
        ready = [row for row in pending if int(row["escena_num"]) not in blocked]
        waves = split_pending(ready, batch_size)
        signatures = {}
        # This is the sole generation retry loop for F13. The caller must not wrap it
        # in another generation loop; reconciliation below is status/download recovery.
        from f13_retry_policy import MAX_TECHNICAL_RETRIES
        retries = min(MAX_TECHNICAL_RETRIES, max(0, int(max_retries)))
        logical_retry_key = "flow:f13:" + hashlib.sha256(
            (os.path.normcase(os.path.abspath(project_path)) + ":" + ",".join(
                f"{int(row['escena_num'])}:{str(row.get('prompt_hash') or row.get('prompt_imagen_nanobanana') or '')}"
                for row in sorted(flow_scenes, key=lambda item: int(item.get("escena_num", 0)))
            )).encode("utf-8")
        ).hexdigest()
        from f13_retry_policy import get_resource_retry_state, record_retry_attempt, clear_retry_state
        prior_retry_state = get_resource_retry_state(logical_retry_key)
        prior_retries = min(MAX_TECHNICAL_RETRIES, int(prior_retry_state.get("retries_used") or 0))
        retries = min(retries, max(0, MAX_TECHNICAL_RETRIES - prior_retries))
        uncertain = None
        exhausted = None
        for index, chunk in enumerate(waves, 1):
            if cancel_check and cancel_check():
                raise RuntimeError("Generación de Flow detenida por el usuario.")
            for attempt in range(1 + retries):
                if cancel_check and cancel_check():
                    raise RuntimeError("Generación de Flow detenida por el usuario.")
                job = None
                try:
                    report_f13_progress(project_path, f"Flow · oleada {index}/{len(waves)} · {len(chunk)} escena(s)")
                    job = queue_image_prompts(project_path, chunk, batch_index=index, batch_total=len(waves),
                                              f13_authorized=f13_authorized, allow_f13_replacement=bool(replace_hashes))
                    if on_job_created:
                        on_job_created(job)
                    collect_generated_images(project_path, job, progress=progress, cancel_check=cancel_check,
                                             initial_wait_seconds=180,
                                             signature_cache=signatures)
                    clear_retry_state(logical_retry_key)
                    break
                except FlowPending as exc:
                    if exc.code in FLOW_RECONCILE_CODES:
                        if job:
                            for recovery_attempt, delay in enumerate(FLOW_RETRY_DELAYS[1:], 2):
                                report_f13_progress(project_path, f"Recuperación de resultado · intento {recovery_attempt}/3 en {delay} s · {exc}")
                                time.sleep(delay)
                                if cancel_check and cancel_check():
                                    raise RuntimeError("Generación de Flow detenida por el usuario.")
                                request_reconciliation(job)
                                try:
                                    collect_generated_images(project_path, job, timeout_seconds=5, initial_wait_seconds=0,
                                                             cancel_check=cancel_check, reconciling=True)
                                    break
                                except FlowPending as recovery_error:
                                    if recovery_error.code not in FLOW_RECONCILE_CODES:
                                        raise
                            else:
                                uncertain = exc
                            break
                        uncertain = exc
                        break
                    if exc.code == "FLOW_SAFE_RETRIES_EXHAUSTED":
                        exhausted = exc
                        break
                    if exc.code != "FLOW_NOT_SUBMITTED":
                        raise
                    retry_state = record_retry_attempt(
                        logical_retry_key, stage="flow_submit", operation_kind="generation",
                        error_code="FLOW_NOT_SUBMITTED",
                        reason=str(exc), max_retries=MAX_TECHNICAL_RETRIES,
                    )
                    if attempt == retries or retry_state.get("status") != "retry_scheduled":
                        exhausted = exc
                        break
                    delay = max(0, int(round(float(retry_state.get("next_retry_ts") or time.time()) - time.time())))
                    report_f13_progress(project_path, f"Envío confirmado como fallido · intento {attempt+2}/3 en {delay} s · {exc}")
                    time.sleep(delay)
        for previous in unresolved:
            if cancel_check and cancel_check():
                raise RuntimeError("Generación de Flow detenida por el usuario.")
            request_reconciliation(previous)
        if exhausted:
            raise FlowPending("FLOW_SAFE_RETRIES_EXHAUSTED", str(exhausted)) from exhausted
        if uncertain:
            raise uncertain
        if blocked:
            recover(project_path, downloads, only_scene_numbers=only_scene_numbers)
            remaining_batches = list(pending_batches(project_path, blocked))
            if remaining_batches:
                for previous in remaining_batches:
                    nums = unresolved_scene_numbers([previous])
                    if nums & reconciled_scene_numbers(previous["folder"]):
                        raise FlowPending("FLOW_DOWNLOAD_PENDING", "Chrome encontró un resultado previo que sigue pendiente de descarga y verificación.")
                    if previous.get("rejects"):
                        raise FlowPending("FLOW_VERIFICATION_PENDING", "Un resultado previo fue descargado pero sigue sin verificación.")
                raise FlowPending("FLOW_AWAITING_RESULT", "Hay escenas con un pedido previo pendiente de reconciliación.")
        return [p for row in flow_scenes if (p := _scene_media_exists(media_dir, int(row["escena_num"])))]

    media_dir = os.path.join(project_path, "media")
    os.makedirs(media_dir, exist_ok=True)
    pending = [s for s in flow_scenes if not _scene_media_exists(media_dir, int(s.get("escena_num", 0)))]
    if not pending:
        return [_scene_media_exists(media_dir, int(s["escena_num"])) for s in flow_scenes]

    batch_size = max(1, min(BATCH_SIZE, int(batch_size or BATCH_SIZE)))
    chunks = [pending[i:i + batch_size] for i in range(0, len(pending), batch_size)]
    base_folder = _safe_folder(project_path)
    total_batches = len(chunks)

    if progress:
        progress(f"📦 Iniciando generación automática en {total_batches} lotes de hasta {batch_size} imágenes ({len(pending)} escenas totales)...")

    def _abort_if_stopped():
        if not os.path.isdir(project_path):
            raise RuntimeError("Carpeta del proyecto eliminada; deteniendo lotes de Flow.")
        if cancel_check and cancel_check():
            raise RuntimeError("Generación de Flow detenida por el usuario.")

    for b_idx, chunk in enumerate(chunks, start=1):
        _abort_if_stopped()
        folder_b = base_folder
        if progress:
            progress(f"🚀 Enviando Lote {b_idx}/{total_batches} ({len(chunk)} escenas) a Google Flow...")
        batch_job = queue_image_prompts(
            project_path,
            chunk,
            batch_index=b_idx,
            batch_total=total_batches,
            folder_override=folder_b,
            replace_active=(b_idx == 1),
        )
        if on_job_created:
            on_job_created(batch_job)
        try:
            collect_generated_images(
                project_path,
                batch_job,
                progress=progress,
                initial_wait_seconds=360,
                inactivity_timeout_seconds=600,
                allow_partial_on_complete=True,
                cancel_check=cancel_check,
            )
        except Exception as exc:
            _abort_if_stopped()
            if "detenida" in str(exc).lower() or "eliminada" in str(exc).lower():
                raise
            if progress:
                progress(f"⚠️ Lote {b_idx}/{total_batches} interrumpido parcialmente ({exc}); verificando y reintentando faltantes...")
        _abort_if_stopped()
        missing_chunk = [
            int(s["escena_num"])
            for s in chunk
            if not _scene_media_exists(media_dir, int(s.get("escena_num", 0)))
        ]
        if missing_chunk:
            _abort_if_stopped()
            if progress:
                progress(f"↻ Reintentando {len(missing_chunk)} escena(s) faltante(s) del Lote {b_idx}/{total_batches}...")
            retry_job = queue_image_prompts(
                project_path,
                chunk,
                only_scene_numbers=missing_chunk,
                batch_index=b_idx,
                batch_total=total_batches,
                folder_override=base_folder,
                replace_active=False,
            )
            if on_job_created:
                on_job_created(retry_job)
            try:
                collect_generated_images(
                    project_path,
                    retry_job,
                    progress=progress,
                    initial_wait_seconds=240,
                    inactivity_timeout_seconds=420,
                    allow_partial_on_complete=True,
                    cancel_check=cancel_check,
                )
            except Exception as exc:
                _abort_if_stopped()
                if "detenida" in str(exc).lower() or "eliminada" in str(exc).lower():
                    raise
                if progress:
                    progress(f"⚠️ Reintento parcial del Lote {b_idx}: {exc}")

    # Barrido final automático por la carpeta de Descargas del proyecto por si quedaron archivos demorados
    _abort_if_stopped()
    import glob as _glob
    _, dl_root = extension_paths()
    dl_dirs = [d for d in sorted(_glob.glob(os.path.join(dl_root, f"{base_folder}*"))) if os.path.isdir(d)]
    for s in flow_scenes:
        sc_num = int(s.get("escena_num", 0))
        if not sc_num or _scene_media_exists(media_dir, sc_num):
            continue
        for dl_d in dl_dirs:
            cand = _find_flow_image(dl_d, sc_num, sc_num)
            if cand and _valid_image(cand):
                dest_png = os.path.join(media_dir, f"escena_{sc_num:03d}.png")
                _save_as_png(cand, dest_png)
                if os.path.isfile(dest_png) and _valid_image(dest_png):
                    _cleanup_staging_file(cand)
                break

    final_missing = [
        s for s in flow_scenes
        if int(s.get("escena_num", 0)) and not _scene_media_exists(media_dir, int(s.get("escena_num", 0)))
    ]
    if final_missing:
        rec_chunks = [final_missing[i:i + batch_size] for i in range(0, len(final_missing), batch_size)]
        for r_idx, r_chunk in enumerate(rec_chunks, start=1):
            _abort_if_stopped()
            if progress:
                progress(f"🔁 Recuperación final automática {r_idx}/{len(rec_chunks)} ({len(r_chunk)} escenas faltantes de {len(flow_scenes)})...")
            rec_job = queue_image_prompts(
                project_path,
                r_chunk,
                batch_index=1,
                batch_total=len(rec_chunks),
                folder_override=base_folder,
                replace_active=False,
            )
            if on_job_created:
                on_job_created(rec_job)
            try:
                collect_generated_images(
                    project_path,
                    rec_job,
                    progress=progress,
                    initial_wait_seconds=300,
                    inactivity_timeout_seconds=480,
                    allow_partial_on_complete=True,
                    cancel_check=cancel_check,
                )
            except Exception as exc:
                _abort_if_stopped()
                if "detenida" in str(exc).lower() or "eliminada" in str(exc).lower():
                    raise
                if progress:
                    progress(f"⚠️ Recuperación final {r_idx}: {exc}")

    # Limpieza automática de la carpeta temporal en Descargas si todo quedó copiado en media/
    for dl_d in [d for d in sorted(_glob.glob(os.path.join(dl_root, f"{base_folder}*"))) if os.path.isdir(d)]:
        # Eliminar archivos restantes que ya existan verificados en media/
        try:
            for fn in list(os.listdir(dl_d)):
                m_sc = re.match(r"^(?:escena_)?0*(\d+)", fn, re.I)
                if m_sc and _scene_media_exists(media_dir, int(m_sc.group(1))):
                    _cleanup_staging_file(os.path.join(dl_d, fn))
        except OSError:
            pass
        _cleanup_downloads_dir(dl_d, remove_all=False)

    collected = [p for s in flow_scenes if (p := _scene_media_exists(media_dir, int(s.get("escena_num", 0))))]
    if progress:
        progress(f"✅ Lotes finalizados: {len(collected)}/{len(flow_scenes)} imágenes guardadas en {media_dir} (Descargas limpia).")
    return collected


def get_flow_media_summary(project_path, scenes=None):
    """Calcula en un único lugar cuántas escenas FLOW_IMAGE están listas y faltantes."""
    if scenes is None:
        art_path = os.path.join(project_path, "escenas_arte.json")
        if os.path.isfile(art_path):
            with open(art_path, encoding="utf-8") as f:
                scenes = json.load(f)
        else:
            scenes = []
    flow_scenes = [
        s for s in (scenes or [])
        if str(s.get("recurso_visual", "FLOW_IMAGE")).upper() == "FLOW_IMAGE"
    ]
    media_dir = os.path.join(project_path, "media")
    ready_count = 0
    pending_scenes = []
    for s in flow_scenes:
        num = int(s.get("escena_num", 0) or 0)
        if num and _scene_media_exists(media_dir, num):
            ready_count += 1
        else:
            pending_scenes.append(s)
    return {
        "total_escenas": len(scenes or []),
        "flow_scenes": flow_scenes,
        "flow_total": len(flow_scenes),
        "flow_ready": ready_count,
        "pending_scenes": pending_scenes,
        "pending_count": len(pending_scenes),
    }


def queue_all_pending(project_path, scenes=None, replace_active=True):
    """Queue all missing FLOW_IMAGE scenes of a project into :5050 in waves of 24."""
    if _f13(project_path):
        raise RuntimeError("Despachá desde Producción F13 con confirmación humana y puente de identidad.")
    summary = get_flow_media_summary(project_path, scenes=scenes)
    flow_scenes = summary["flow_scenes"]
    pending = summary["pending_scenes"]
    os.makedirs(os.path.join(project_path, "media"), exist_ok=True)
    if not pending:
        return {"ok": True, "queued": 0, "waves": 0, "total": 0, "total_flow": len(flow_scenes), "folder": ""}

    ensure_bridge()
    folder = _safe_folder(project_path)
    references = _encoded_references()
    scenes_payload = []
    prompts = []
    for s in pending:
        pr = str(s.get("prompt_imagen_nanobanana", "")).strip()
        if not pr:
            continue
        scenes_payload.append({
            "escena_num": int(s.get("escena_num", len(scenes_payload) + 1)),
            "personaje_id": str(s.get("personaje_id") or "EL_HOY").upper(),
            "prompt": pr,
        })
        prompts.append(pr)
    if not scenes_payload:
        return {"ok": True, "queued": 0, "waves": 0, "total": 0, "total_flow": len(flow_scenes), "folder": folder}

    resp = requests.post(
        f"{API}/v1/automaton/run",
        headers=_bridge_headers(),
        json={
            "instruction": f"Pendientes del sistema ({len(scenes_payload)} escenas en tandas de {BATCH_SIZE}) para {os.path.basename(project_path)}",
            "mode": "imageToImage" if references else "textToImage",
            "aspectRatio": "16:9",
            "outputs": 1,
            "model": "Nano Banana 2.1",
            "quality": "default",
            "delayMin": 0,
            "delayMax": 0,
            "concurrentPrompts": min(BATCH_SIZE, max(1, len(scenes_payload))),
            "burstMode": True,
            "compoundMode": True,
            "folder": folder,
            "project_path": os.path.abspath(project_path),
            "replaceActive": bool(replace_active),
            "references": references,
            "scenes": scenes_payload,
            "prompts": prompts,
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


def _encode_image_bytes_as_ref(raw_bytes: bytes, name: str, label: str) -> dict | None:
    """Encode raw image bytes to a clean 16:9/1024px JPEG data-URL reference object for Flow."""
    import base64
    from io import BytesIO
    from PIL import Image, ImageOps

    if not raw_bytes:
        return None
    try:
        with Image.open(BytesIO(raw_bytes)) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            im.thumbnail((1280, 1280))
            buf = BytesIO()
            im.save(buf, format="JPEG", quality=88, optimize=True)
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        return {
            "base64": f"data:image/jpeg;base64,{b64}",
            "name": name,
            "label": label,
        }
    except Exception:
        return None


def _download_ref_thumb_bytes(url: str) -> bytes | None:
    clean_url = str(url or "").strip()
    if not clean_url or not clean_url.startswith(("http://", "https://")):
        return None
    try:
        r = requests.get(clean_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        if r.ok and len(r.content) > 2048:
            return r.content
    except Exception:
        pass
    return None


def _build_side_by_side_clone_ref(orig_thumb_bytes: bytes, char_id: str) -> dict | None:
    """Combine original thumbnail (left) + Reinicia 3D character (right) into one guide image for 1-prompt Flow."""
    import base64
    from io import BytesIO
    from PIL import Image, ImageOps
    import reference_assets

    char_raw = None
    for ref in reference_assets.list_references():
        if ref.get("exists") and str(ref.get("role", "")).upper() == char_id:
            try:
                char_raw = reference_assets.read_reference_bytes(ref)
            except Exception:
                char_raw = None
            break
    if not orig_thumb_bytes or not char_raw:
        return None
    try:
        with Image.open(BytesIO(orig_thumb_bytes)) as im_orig, Image.open(BytesIO(char_raw)) as im_char:
            orig_rgb = ImageOps.fit(ImageOps.exif_transpose(im_orig).convert("RGB"), (960, 540), method=Image.Resampling.LANCZOS)
            char_rgb = ImageOps.fit(ImageOps.exif_transpose(im_char).convert("RGB"), (540, 540), method=Image.Resampling.LANCZOS)
            board = Image.new("RGB", (1520, 540), (12, 14, 18))
            board.paste(orig_rgb, (0, 0))
            board.paste(char_rgb, (980, 0))
            buf = BytesIO()
            board.save(buf, format="JPEG", quality=88, optimize=True)
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        return {
            "base64": f"data:image/jpeg;base64,{b64}",
            "name": f"clone_{char_id.lower()}.jpg",
            "label": f"Clone guide ({char_id})",
        }
    except Exception:
        return None


def send_thumbnail_to_flow(
    prompt_en: str,
    character: str = "EL_HOY",
    project_path: str = "",
    replace_active: bool = True,
    source_thumb_url: str = "",
    source_thumb_bytes: bytes | None = None,
):
    """Queue a single 16:9 Reinicia thumbnail generation order into Chrome Flow extension (:5050) using ONLY clean character refs."""
    clean_prompt = str(prompt_en or "").strip()
    if not clean_prompt:
        raise ValueError("Falta la instrucción en inglés para enviar a Google Flow.")
    ensure_bridge(wait_seconds=8)
    _, download_dir = extension_paths()
    char_id = str(character or "EL_HOY").strip().upper()
    if char_id not in ("EL_AHORA", "EL_MANANA", "EL_HOY", "PLANO_CONJUNTO"):
        char_id = "EL_HOY"
    folder = "reinicia_miniaturas_tmp"
    _cleanup_downloads_dir(os.path.join(download_dir, folder), remove_all=True)
    # IMPORTANT: Send ONLY Reinicia's clean character references (never foreign YouTube thumbnails with baked-in text!)
    references = _encoded_references()
    staging_dir = os.path.join(D, "work", "seo_flow_staging")
    os.makedirs(staging_dir, exist_ok=True)

    try:
        resp = requests.post(
            f"{API}/v1/automaton/run",
            headers=_bridge_headers(),
            json={
                "instruction": f"Miniatura 16:9 Reinicia ({char_id}) · Estilo PicsArt / YouTube Viral",
                "mode": "imageToImage" if references else "textToImage",
                "aspectRatio": "16:9",
                "outputs": 1,
                "model": "Nano Banana 2.1",
                "quality": "default",
                "delayMin": 0,
                "delayMax": 0,
                "concurrentPrompts": 1,
                "burstMode": False,
                "compoundMode": True,
                "folder": folder,
                "project_path": staging_dir,
                "replaceActive": bool(replace_active),
                "references": references,
                "scenes": [{"escena_num": 1, "personaje_id": char_id, "prompt": clean_prompt}],
                "prompts": [clean_prompt],
            },
            timeout=25,
        )
        resp.raise_for_status()
        data = resp.json()
    except (requests.RequestException, ValueError) as exc:
        raise RuntimeError(f"No pude enviar la orden de miniatura a la extensión Flow: {exc}") from exc

    if data.get("ok") is not True:
        raise RuntimeError(str(data.get("error") or "La extensión Flow rechazó la orden de miniatura."))

    return {
        "ok": True,
        "folder": folder,
        "character": char_id,
        "prompt": clean_prompt,
        "output_dir": os.path.join(download_dir, folder),
    }


def poll_flow_thumbnail_result(folder: str, dest_base_png: str):
    """Non-blocking check whether Flow extension finished downloading the generated thumbnail image."""
    clean_folder = os.path.basename(str(folder or "").strip())
    if not clean_folder:
        return {"status": "error", "error": "Identificador de carpeta Flow vacío."}
    _, download_dir = extension_paths()
    output_dir = os.path.join(download_dir, clean_folder)
    auto_state = _fetch_automaton_status()
    same_folder = auto_state.get("folder") == clean_folder
    dl_files = auto_state.get("downloaded_files") if same_folder else None

    candidate = _find_flow_image(output_dir, 1, 1, downloaded_files=dl_files)
    if not candidate and os.path.isdir(output_dir):
        valid_exts = {".png", ".jpg", ".jpeg", ".jfif", ".webp"}
        for name in sorted(os.listdir(output_dir)):
            p = os.path.join(output_dir, name)
            if os.path.isfile(p) and os.path.splitext(name)[1].lower() in valid_exts:
                candidate = p
                break

    if candidate and os.path.isfile(candidate):
        try:
            s1 = os.path.getsize(candidate)
            time.sleep(0.15)
            s2 = os.path.getsize(candidate)
            if s1 == s2 and s2 >= 128 and _valid_image(candidate):
                os.makedirs(os.path.dirname(os.path.abspath(dest_base_png)), exist_ok=True)
                _save_as_png(candidate, dest_base_png)
                if os.path.isfile(dest_base_png) and _valid_image(dest_base_png):
                    _cleanup_staging_file(candidate)
                    _cleanup_downloads_dir(output_dir, remove_all=False)
                return {"status": "ready", "base_path": dest_base_png, "raw_file": candidate}
        except OSError:
            pass

    if same_folder and auto_state.get("state") == "error":
        return {
            "status": "error",
            "error": auto_state.get("error") or auto_state.get("detail") or "Error generando miniatura en Google Flow.",
        }
    return {
        "status": "pending",
        "state": auto_state.get("state") if same_folder else "queued",
        "detail": (auto_state.get("detail") if same_folder else "") or "Google Flow está generando la miniatura 16:9 en Chrome…",
    }


def send_three_thumbnails_to_flow(variant_specs: list[dict], replace_active: bool = True):
    """Queue 3 distinct A/B/C 16:9 thumbnails to Flow (:5050) with strict per-variant ref isolation (1 char 3D vs 0-ref 2D sketch vs PicsArt)."""
    specs = list(variant_specs or [])[:3]
    if not specs:
        raise ValueError("Faltan las variantes A/B/C para enviar a Google Flow.")
    ensure_bridge(wait_seconds=8)
    _, download_dir = extension_paths()
    folder = "reinicia_miniaturas_ab3_tmp"
    _cleanup_downloads_dir(os.path.join(download_dir, folder), remove_all=True)
    # Upload ONLY Reinicia's clean character sheets; compoundMode=False lets ai-bridge.js attach:
    # - ONLY 1 character ref for single-character 3D variants (vidIQ Rule 4 & 6: never bleed 3 characters together)
    # - ZERO 3D refs (textToImage) for SKETCH_2D / NONE hand-drawn chalk variants!
    references = _encoded_references()
    staging_dir = os.path.join(D, "work", "seo_flow_staging", folder)
    shutil.rmtree(staging_dir, ignore_errors=True)
    os.makedirs(staging_dir, exist_ok=True)

    scenes_payload = []
    prompts = []
    for idx, sp in enumerate(specs, start=1):
        raw_ch = str(sp.get("character") or "EL_HOY").strip().upper()
        if raw_ch in ("NONE", "SKETCH_2D", "SIN_PERSONAJE", "TRAZO_2D"):
            ch = "NONE"
        elif raw_ch in ("EL_AHORA", "EL_MANANA", "EL_HOY", "PLANO_CONJUNTO"):
            ch = raw_ch
        else:
            ch = "EL_HOY"
        pr = str(sp.get("flow_prompt_en") or sp.get("flow_prompt") or "").strip()
        if not pr:
            raise ValueError(f"Falta prompt en inglés para la variante {idx}.")
        scenes_payload.append({"escena_num": idx, "personaje_id": ch, "prompt": pr})
        prompts.append(pr)

    try:
        resp = requests.post(
            f"{API}/v1/automaton/run",
            headers=_bridge_headers(),
            json={
                "instruction": "Pack A/B/C (18x 3D Oscuro 1-personaje + 11x Trazo 2D + PicsArt Tema)",
                "mode": "imageToImage" if references else "textToImage",
                "aspectRatio": "16:9",
                "outputs": 1,
                "model": "Nano Banana 2.1",
                "quality": "default",
                "delayMin": 0,
                "delayMax": 0,
                "concurrentPrompts": len(prompts),
                "burstMode": True,
                "compoundMode": False,
                "folder": folder,
                "project_path": staging_dir,
                "replaceActive": bool(replace_active),
                "references": references,
                "scenes": scenes_payload,
                "prompts": prompts,
            },
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
    except (requests.RequestException, ValueError) as exc:
        raise RuntimeError(f"No pude enviar las 3 miniaturas a la extensión Flow: {exc}") from exc

    if data.get("ok") is not True:
        raise RuntimeError(str(data.get("error") or "La extensión Flow rechazó el lote A/B/C."))

    return {
        "ok": True,
        "folder": folder,
        "count": len(prompts),
        "staging_dir": staging_dir,
        "output_dir": os.path.join(download_dir, folder),
    }


def poll_three_flow_thumbnails_result(folder: str, dest_dir: str, count: int = 3):
    """Check progress/completion for the 3-variant A/B/C thumbnail batch from Flow (:5050)."""
    clean_folder = os.path.basename(str(folder or "").strip())
    if not clean_folder:
        return {"status": "error", "error": "Identificador de lote A/B/C vacío."}
    _, download_dir = extension_paths()
    output_dir = os.path.join(download_dir, clean_folder)
    staging_media = os.path.join(D, "work", "seo_flow_staging", clean_folder, "media")
    auto_state = _fetch_automaton_status()
    same_folder = auto_state.get("folder") == clean_folder
    dl_files = auto_state.get("downloaded_files") if same_folder else None

    os.makedirs(dest_dir, exist_ok=True)
    ready_paths = {}
    for idx in range(1, count + 1):
        out_png = os.path.join(dest_dir, f"var_{idx}_raw.png")
        if os.path.isfile(out_png) and os.path.getsize(out_png) >= 128 and _valid_image(out_png):
            ready_paths[idx] = out_png
            continue
        cand = None
        for search_dir in (staging_media, output_dir):
            cand = _find_flow_image(search_dir, idx, idx, downloaded_files=dl_files)
            if cand and os.path.isfile(cand):
                break
        if cand and os.path.isfile(cand):
            try:
                s1 = os.path.getsize(cand)
                time.sleep(0.12)
                s2 = os.path.getsize(cand)
                if s1 == s2 and s2 >= 128 and _valid_image(cand):
                    _save_as_png(cand, out_png)
                    ready_paths[idx] = out_png
            except OSError:
                pass

    if len(ready_paths) >= count:
        _cleanup_downloads_dir(output_dir, remove_all=True)
        return {"status": "ready", "paths": [ready_paths[i] for i in range(1, count + 1)], "ready_count": len(ready_paths)}

    if same_folder and auto_state.get("state") == "error":
        return {
            "status": "error",
            "ready_count": len(ready_paths),
            "error": auto_state.get("error") or auto_state.get("detail") or "Error generando pack A/B/C en Google Flow.",
        }
    return {
        "status": "pending",
        "ready_count": len(ready_paths),
        "total": count,
        "state": auto_state.get("state") if same_folder else "queued",
        "detail": (auto_state.get("detail") if same_folder else "") or f"Generando miniaturas A/B/C en Flow ({len(ready_paths)}/{count} listas)…",
    }

