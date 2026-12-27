"""Fábrica 13 — Resource Discovery, Effective Planning & Functional QA Helpers.

Lightweight, zero-new-dependency support module imported by scripts/f13_tool.py:
- Direct discovery of executable local resources (Lemo-Opuscar demos & core,
  HyperFrames Registry blocks, Remotion components, GSAP plugins, Three.js,
  Matter.js, Rough.js, D3, p5, f13_raster.py, and assets/f13_kit).
- Plan validation (art_bible.json + storyboard.json) & subagent brief export.
- Post-ducking music audibility measurement & auto-calibration helpers.
- Fast temporal stillness, blank/seam continuity, and storyboard-to-code QA.
"""
from __future__ import annotations

import json
import math
import re
import subprocess
import wave
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image


# ---------------------------------------------------------------------------
# 1. Executable Resource Discovery & Local Library Resolution
# ---------------------------------------------------------------------------

def local_library_registry(root: Path) -> dict[str, dict[str, Any]]:
    """Map short library keys to verified local files in node_modules / assets / knowledge."""
    nm = root / "node_modules"
    kit = root / "assets" / "f13_kit"
    lemo_core = root / "knowledge" / "audiovisual" / "lemo-opuscar" / "core"
    gsap_dist = nm / "gsap" / "dist"

    gsap_plugins = sorted(
        p.stem.replace(".min", "")
        for p in (gsap_dist.glob("*.min.js") if gsap_dist.is_dir() else [])
        if p.name != "gsap.min.js"
    )
    three_jsm = nm / "three" / "examples" / "jsm"
    three_addons = [
        rel
        for rel in (
            "geometries/RoundedBoxGeometry.js",
            "geometries/TextGeometry.js",
            "loaders/SVGLoader.js",
            "loaders/FontLoader.js",
            "lines/Line2.js",
            "postprocessing/EffectComposer.js",
            "postprocessing/RenderPass.js",
            "postprocessing/UnrealBloomPass.js",
            "postprocessing/BokehPass.js",
            "postprocessing/OutputPass.js",
        )
        if (three_jsm / rel).is_file()
    ]

    entries: dict[str, dict[str, Any]] = {
        "craft": {
            "kind": "f13_kit",
            "files": [kit / "f13_craft.js"],
            "script_tag": True,
            "role": "Dibujo orgánico, texturas cacheadas, personajes articulados/expresivos, manos, 2.5D y capas Flow/parallax",
            "global": "window.F13Craft",
        },
        "motion": {
            "kind": "f13_kit",
            "files": [kit / "f13_motion.js"],
            "script_tag": True,
            "role": "IK de dos huesos (twoBone) y estelas deterministas (sampleTrail)",
            "global": "window.F13Motion",
        },
        "cinema": {
            "kind": "f13_kit",
            "files": [kit / "f13_cinema.js"],
            "script_tag": True,
            "role": "Cámara virtual, subtítulos Whisper, timeline GSAP determinista, grano/viñeta y clips de transición",
            "global": "window.F13Cinema",
        },
        "gsap": {
            "kind": "npm_local",
            "files": [gsap_dist / "gsap.min.js"],
            "plugins": gsap_plugins,
            "script_tag": True,
            "role": "Timelines deterministas + plugins avanzados (SplitText, MorphSVGPlugin, DrawSVGPlugin, MotionPathPlugin, Flip, Physics2DPlugin)",
            "usage": "scaffold --gsap-plugin SplitText --gsap-plugin MorphSVGPlugin",
        },
        "three": {
            "kind": "npm_local",
            "files": [nm / "three" / "build" / "three.module.js", nm / "three" / "build" / "three.core.js"],
            "addons_dir": str(three_jsm) if three_jsm.is_dir() else "",
            "addons": three_addons,
            "script_tag": False,
            "role": "Escenarios 3D WebGL, luces, materiales, cámaras y postprocesado determinista (preserveDrawingBuffer: true)",
            "usage": "import * as THREE from './assets/libs/three.module.js';",
        },
        "matter": {
            "kind": "npm_local",
            "files": [nm / "matter-js" / "build" / "matter.min.js"],
            "script_tag": True,
            "role": "Física rígida 2D, colisiones y acumulación con paso fijo Engine.update(engine, 1000/30)",
            "global": "window.Matter",
        },
        "rough": {
            "kind": "npm_local",
            "files": [nm / "roughjs" / "bundled" / "rough.js"],
            "script_tag": True,
            "role": "Ilustración orgánica artesanal determinista ({ seed: constante })",
            "global": "window.rough",
        },
        "d3": {
            "kind": "npm_local",
            "files": [nm / "d3" / "dist" / "d3.min.js"],
            "script_tag": True,
            "role": "Curvas, escalas, layouts, arcos y visualizaciones dinámicas puras en t",
            "global": "window.d3",
        },
        "p5": {
            "kind": "npm_local",
            "files": [nm / "p5" / "lib" / "p5.min.js"],
            "script_tag": True,
            "role": "Arte generativo y animación procedural determinista (noLoop + randomSeed + redraw)",
            "global": "window.p5",
        },
        "lemo-core": {
            "kind": "lemo_opuscar",
            "files": [lemo_core / "lib.js"],
            "extra_dirs": [str(p) for p in sorted(lemo_core.iterdir()) if p.is_dir()] if lemo_core.is_dir() else [],
            "script_tag": False,
            "role": "Interpolación cúbica monótona, resortes, ruido con semilla y utilidades Lemo-Opuscar",
            "usage": "import { monotone, track, spring, mulberry } from './assets/libs/lib.js';",
        },
        "f13_raster": {
            "kind": "python_local",
            "files": [root / "f13_raster.py"],
            "script_tag": False,
            "role": "Ilustración raster procedural en Python (Pillow + NumPy) y exportación directa a MP4 mudo H.264",
            "usage": "from f13_raster import plate, cubic_path, light, render_clip",
        },
    }
    for info in entries.values():
        info["available"] = all(Path(f).is_file() for f in info["files"])
        info["file_paths"] = [str(f) for f in info["files"]]
    return entries


def resolve_local_lib_files(root: Path, lib_names: list[str]) -> list[tuple[Path, bool]]:
    """Return list of (source_path, add_script_tag) for requested --lib keys."""
    reg = local_library_registry(root)
    resolved: list[tuple[Path, bool]] = []
    seen: set[Path] = set()
    for raw in lib_names or []:
        key = str(raw or "").strip().lower()
        if not key:
            continue
        if key not in reg:
            raise ValueError(f"Librería local desconocida: {key!r}. Disponibles: {sorted(reg.keys())}")
        entry = reg[key]
        if not entry["available"]:
            raise ValueError(f"Librería '{key}' no encontrada en disco: {entry['file_paths']}")
        for fpath in entry["files"]:
            p = Path(fpath)
            if p not in seen:
                seen.add(p)
                resolved.append((p, bool(entry.get("script_tag"))))
    return resolved


def discover_lemo_styles(root: Path, query: str = "", runnable_only: bool = False) -> list[dict[str, Any]]:
    """List Lemo-Opuscar styles including executable demo/ entry points."""
    styles_dir = root / "knowledge" / "audiovisual" / "lemo-opuscar" / "styles"
    q = (query or "").strip().lower()
    items: list[dict[str, Any]] = []
    if not styles_dir.is_dir():
        return items
    for d in sorted(styles_dir.iterdir()):
        if not d.is_dir() or d.name.startswith("_"):
            continue
        style_md = d / "STYLE.md"
        demo_md = d / "DEMO.md"
        demo_dir = d / "demo"
        demo_entry = ""
        demo_files: list[str] = []
        if demo_dir.is_dir():
            htmls = sorted(demo_dir.glob("*.html"))
            preferred = demo_dir / "index.html"
            if preferred.is_file():
                demo_entry = str(preferred)
            elif htmls:
                demo_entry = str(htmls[0])
            demo_files = [
                p.relative_to(demo_dir).as_posix()
                for p in sorted(demo_dir.iterdir())
                if p.is_file() and p.suffix.lower() in {".html", ".js", ".mjs", ".css", ".py"}
            ][:12]
        has_demo = bool(demo_entry or demo_files)
        if runnable_only and not has_demo:
            continue
        if q and q not in d.name.lower() and not any(q in f.lower() for f in demo_files):
            continue
        items.append({
            "slug": d.name,
            "has_demo": has_demo,
            "demo_entry": demo_entry,
            "demo_files": demo_files,
            "style_md": str(style_md) if style_md.is_file() else "",
            "demo_md": str(demo_md) if demo_md.is_file() else "",
        })
    return items


def discover_hyperframes_registry(root: Path, query: str = "") -> dict[str, Any]:
    """List locally recovered HyperFrames Registry blocks + CLI catalog hint."""
    reg_dir = root / "knowledge" / "audiovisual" / "hyperframes-registry"
    q = (query or "").strip().lower()
    local_blocks: list[dict[str, Any]] = []
    if reg_dir.is_dir():
        for f in sorted(reg_dir.rglob("*.html")):
            rel = f.relative_to(reg_dir).as_posix()
            if q and q not in rel.lower() and q not in f.stem.lower():
                continue
            local_blocks.append({
                "id": f.stem,
                "path": str(f),
                "relative": rel,
            })
    return {
        "local_blocks_count": len(local_blocks),
        "local_blocks": local_blocks,
        "cli_catalog_command": (
            f'bun ./node_modules/hyperframes/dist/cli.js catalog --query "{query or "transition"}" --json'
        ),
        "recovered_index": str(root / "knowledge" / "audiovisual" / "IMPLEMENTACIONES_RECUPERADAS.md"),
    }


def discover_remotion_components(root: Path, query: str = "") -> list[dict[str, Any]]:
    """Scan real TSX/TS visual components inside remotion/src/."""
    src_dir = root / "remotion" / "src"
    q = (query or "").strip().lower()
    items: list[dict[str, Any]] = []
    if not src_dir.is_dir():
        return items
    for f in sorted(src_dir.rglob("*.tsx")):
        rel = f.relative_to(src_dir).as_posix()
        if q and q not in rel.lower() and q not in f.stem.lower():
            continue
        category = f.parent.relative_to(src_dir).as_posix()
        items.append({
            "name": f.stem,
            "category": category,
            "path": str(f),
            "relative": f"remotion/src/{rel}",
        })
    return items


# ---------------------------------------------------------------------------
# 2. Effective Planning Validation & Subagent Context Packaging
# ---------------------------------------------------------------------------

_ACTING_KEYWORDS = re.compile(
    r"\b(dialogo|di[aá]logo|actuaci[oó]n|act[uú]a|confrontaci[oó]n|gesto|expresi[oó]n|"
    r"reacci[oó]n|personaje|camina|corre|agarra|mira|conversa|discute|acting|dialogue)\b",
    re.IGNORECASE,
)
_STATIC_ONLY_KEYWORDS = re.compile(
    r"\b(drawmediashot|flat_plate|imagen_estatica|imagen_fija|static_plate_only|ken_burns)\b",
    re.IGNORECASE,
)


def extract_storyboard_scenes(story: dict[str, Any]) -> tuple[str, list[dict[str, Any]]]:
    """Extract normalized scenes from either continuous (scenes[]) or chapter-based (chapters[]) storyboards."""
    if not isinstance(story, dict):
        return "unknown", []
    top_scenes = story.get("scenes")
    if isinstance(top_scenes, list) and top_scenes:
        out = []
        for idx, sc in enumerate(top_scenes, 1):
            if isinstance(sc, dict):
                out.append({"chapter_id": str(sc.get("chapter_id") or "main"), "_idx": idx, **sc})
        return str(story.get("composition_mode") or "continuous"), out

    chapters = story.get("chapters")
    if isinstance(chapters, list) and chapters:
        out = []
        for c_idx, ch in enumerate(chapters, 1):
            if not isinstance(ch, dict):
                continue
            cid = str(ch.get("chapter_id") or ch.get("id") or f"ch{c_idx:02d}")
            ch_scenes = ch.get("scenes") or ch.get("beats") or ch.get("shots") or []
            if isinstance(ch_scenes, list) and ch_scenes:
                for s_idx, sc in enumerate(ch_scenes, 1):
                    if isinstance(sc, dict):
                        out.append({"chapter_id": cid, "_idx": s_idx, **sc})
            elif any(ch.get(k) for k in ("action", "visual", "visual_approach", "initial_state", "summary")):
                # Chapter-level unit acting as a scene specification
                out.append({"chapter_id": cid, "_idx": c_idx, **ch})
        return str(story.get("composition_mode") or "chapters"), out
    return str(story.get("composition_mode") or "empty"), []


_FAMILY_PATTERNS = {
    "Three.js": r"\bthree(?:\.?js)?\b",
    "Matter.js": r"\bmatter(?:\.?js)?\b",
    "Rough.js": r"\brough(?:\.?js)?\b",
    "GSAP": r"\b(?:gsap|morphsvg|drawsvg|motionpath|physics2d|splittext|flip)(?:plugin)?\b",
    "Registry": r"\b(?:hyperframes[- ]registry|camera-dolly-zoom|match-cut|beat-freeze-cut)\b",
    "Lemo": r"\blemo[- ](?:opuscar|core)\b",
    "F13Craft": r"\bf13craft\b",
    "D3": r"\bd3(?:\.?js)?\b",
    "p5": r"\bp5(?:\.?js)?\b",
    "Remotion": r"\bremotion\b",
}


def _longform_warnings(story, scenes, state):
    def seconds(value):
        try:
            return float(value)
        except (TypeError, ValueError):
            return 0.0

    chapters = story.get("chapters") or []
    duration = max(
        *(seconds(doc.get(k)) for doc in (story, state)
          for k in ("duration_sec", "total_duration_sec", "target_duration_sec")),
        *(60 * seconds(doc.get("target_duration_min")) for doc in (story, state)),
        sum(seconds(ch.get("duration_sec")) for ch in chapters if isinstance(ch, dict)),
        sum(seconds(s.get("duration_sec")) for s in scenes),
        max((seconds(s.get("end_sec", s.get("end"))) for s in scenes), default=0),
    )
    if duration < 480 and max(len(chapters), len({str(s.get("chapter_id")) for s in scenes})) < 4:
        return []

    warnings, missing, cliches = [], [], []
    families = set()
    first_chapter = scenes[0].get("chapter_id") if scenes else "main"
    changes = set()
    previous_shot = ""
    for i, sc in enumerate(scenes, 1):
        sid = str(sc.get("id") or sc.get("scene_id") or i)
        tools = f"{sc.get('tools', '')} {sc.get('tech_family', '')}".lower()
        found = {name for name, pattern in _FAMILY_PATTERNS.items() if re.search(pattern, tools)}
        families.update(found)
        if not found and not re.search(r"\b(?:canvas|f13cinema|f13motion|f13_raster)\b", tools):
            missing.append(sid)

        action = str(sc.get("visible_action") or sc.get("action") or "").strip().lower()
        visual = " ".join(str(sc.get(k, "")) for k in (
            "initial_state", "final_state", "visual", "summary", "motif", "framing", "visual_approach"
        )).lower() + " " + action
        if sc.get("intentional_callback") is not True and re.search(
            r"\b(?:reloj(?:es)?|checklists?|lista de tareas|engranajes?|círculos? numerados|"
            r"c[ií]rculos?.{0,20}1\D{1,5}2\D{1,5}3)\b", visual
        ):
            cliches.append(sid)

        if sc.get("chapter_id") not in ("ch01", first_chapter):
            continue
        start = sc.get("start_sec", sc.get("start"))
        if not isinstance(start, (int, float)) or not 0 <= start < 30:
            continue
        shot = str(sc.get("framing") or sc.get("camera") or sc.get("shot") or "").strip().lower()
        initial, final = sc.get("initial_state"), sc.get("final_state")
        if (initial and final and initial != final) or (shot and previous_shot and shot != previous_shot):
            changes.add(start)
        if shot:
            previous_shot = shot

    if missing:
        warnings.append(f"WARN · Declarar herramientas reconocibles en tools o tech_family para {', '.join(missing[:8])}.")
    if len(families) < 3:
        warnings.append(f"WARN · Casting insuficiente ({len(families)}/3 familias). Diversificar la ejecución más allá de Canvas plano.")
    if len(cliches) > 2:
        warnings.append(f"WARN · Clichés repetidos en {', '.join(cliches[:8])}. Revisar o marcar intentional_callback si corresponde.")
    if len(changes) < 4:
        warnings.append(f"WARN · ch01 (0–30 s) acredita {len(changes)}/4 cambios. Indicar start_sec y cambio de estado o plano.")
    return warnings


def validate_episode_plan(ep_dir: Path) -> dict[str, Any]:
    """Validate art_bible.json and storyboard.json for real, actionable creative decisions."""
    art_path = ep_dir / "art_bible.json"
    story_path = ep_dir / "storyboard.json"
    blocking: list[str] = []
    warnings: list[str] = []

    def _load(p: Path) -> dict[str, Any]:
        if not p.is_file() or p.stat().st_size == 0:
            return {}
        try:
            data = json.loads(p.read_text(encoding="utf-8-sig"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    art = _load(art_path)
    story = _load(story_path)

    # Art Bible checks
    if not art:
        blocking.append("art_bible.json falta o está vacío.")
    else:
        if art.get("status") == "draft_empty":
            blocking.append("art_bible.json sigue marcado como 'draft_empty'; completá decisiones reales de arte.")
        palette = art.get("palette")
        if not isinstance(palette, dict) or not palette:
            blocking.append("art_bible.json tiene 'palette' vacío.")
        typo = art.get("typography")
        if not isinstance(typo, dict) or not typo:
            blocking.append("art_bible.json tiene 'typography' vacío.")
        has_world = any(
            bool(art.get(k))
            for k in ("visual_world", "aesthetic_direction", "materials", "lighting", "camera_grammar", "motion_rules")
        )
        if not has_world:
            blocking.append("art_bible.json no define dirección visual (visual_world/materials/lighting/camera_grammar/motion_rules).")
        if not art.get("flow_layering_strategy") and not art.get("layering_rules"):
            warnings.append(
                "art_bible.json no especifica 'flow_layering_strategy' (cómo separar capas/actuación vs. placas planas)."
            )

    # Storyboard checks
    mode, scenes = extract_storyboard_scenes(story)
    flat_plate_risks: list[str] = []
    incomplete_scenes: list[str] = []
    tools_declared: set[str] = set()

    if not story or not scenes:
        blocking.append("storyboard.json no contiene escenas ni bloques planificados (scenes[] / chapters[].scenes[]). ")
    else:
        warnings.extend(_longform_warnings(story, scenes, _load(ep_dir / "episode_state.json")))
        if story.get("status") == "draft_empty":
            blocking.append("storyboard.json sigue marcado como 'draft_empty'.")
        if not story.get("hook_strategy") and not story.get("promise_alignment"):
            warnings.append("storyboard.json no declara 'hook_strategy' ni 'promise_alignment' (contrato título-miniatura-inicio).")

        for idx, sc in enumerate(scenes, 1):
            sid = str(sc.get("id") or sc.get("scene_id") or f"scene_{idx:02d}")
            has_action = any(
                bool(str(sc.get(k) or "").strip())
                for k in ("action", "visible_action", "initial_state", "final_state", "summary", "visual")
            )
            has_exec = any(
                bool(sc.get(k))
                for k in ("visual_approach", "engine", "tools", "tech_family", "layering_mode", "framing", "camera")
            )
            if not has_action or not has_exec:
                incomplete_scenes.append(sid)

            # Collect tools/techniques declared
            for tk in ("tools", "tech_family", "libraries", "resources"):
                val = sc.get(tk)
                if isinstance(val, list):
                    tools_declared.update(str(x).strip() for x in val if str(x).strip())
                elif isinstance(val, str) and val.strip():
                    tools_declared.add(val.strip())
            if sc.get("engine"):
                tools_declared.add(str(sc["engine"]).strip())

            # Detect flat-plate trap: scene requires acting/dialogue but only plans a flat static image
            blob_action = " ".join(
                str(sc.get(k) or "") for k in ("action", "visible_action", "summary", "emotion", "visual")
            )
            blob_mode = " ".join(
                str(sc.get(k) or "") for k in ("layering_mode", "visual_approach", "execution_plan")
            )
            if _ACTING_KEYWORDS.search(blob_action) and _STATIC_ONLY_KEYWORDS.search(blob_mode):
                if not sc.get("intentional_still"):
                    flat_plate_risks.append(sid)

        if incomplete_scenes:
            warnings.append(
                f"Escenas con especificación incompleta (falta acción o ejecución visual): {', '.join(incomplete_scenes[:8])}"
            )
        if flat_plate_risks:
            warnings.append(
                f"Posible trampa de imagen plana (actuación/diálogo asignado a placa estática única): {', '.join(flat_plate_risks)}"
            )

    return {
        "ok": len(blocking) == 0,
        "episode_dir": str(ep_dir),
        "composition_mode": mode,
        "scenes_count": len(scenes),
        "tools_declared": sorted(tools_declared),
        "blocking_issues": blocking,
        "warnings": warnings,
        "art_bible_present": bool(art),
        "storyboard_present": bool(story),
    }


def export_plan_context_js(ep_dir: Path, out_js: Path, chapter: str | None = None) -> dict[str, Any]:
    """Export art_bible + storyboard slice as deterministic window.__F13_PLAN JS inside a composition."""
    def _load(p: Path) -> dict[str, Any]:
        if not p.is_file():
            return {}
        try:
            d = json.loads(p.read_text(encoding="utf-8-sig"))
            return d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            return {}

    art = _load(ep_dir / "art_bible.json")
    story = _load(ep_dir / "storyboard.json")
    mode, scenes = extract_storyboard_scenes(story)
    if chapter and chapter not in ("main", "episode", "all"):
        filtered = [s for s in scenes if str(s.get("chapter_id") or "") == chapter]
        if filtered:
            scenes = filtered

    compact_scenes = []
    for idx, sc in enumerate(scenes, 1):
        compact_scenes.append({
            "id": str(sc.get("id") or sc.get("scene_id") or f"s{idx:02d}"),
            "chapter_id": str(sc.get("chapter_id") or chapter or "main"),
            "start_sec": sc.get("start_sec", sc.get("start")),
            "end_sec": sc.get("end_sec", sc.get("end")),
            "action": sc.get("action") or sc.get("visible_action") or sc.get("summary") or "",
            "layering_mode": sc.get("layering_mode") or "",
            "tools": sc.get("tools") or [],
            "intentional_still": bool(sc.get("intentional_still", False)),
        })

    payload = {
        "title": art.get("title") or story.get("title") or ep_dir.name,
        "composition_mode": mode,
        "palette": art.get("palette") or {},
        "typography": art.get("typography") or {},
        "safe_zones": art.get("safe_zones") or {"subtitle_bottom_px": 170, "margin_x_px": 96, "margin_top_px": 72},
        "characters": art.get("characters") or [],
        "scenes": compact_scenes,
    }
    out_js.parent.mkdir(parents=True, exist_ok=True)
    out_js.write_text(
        "window.__F13_PLAN = " + json.dumps(payload, ensure_ascii=False, indent=2) + ";\n",
        encoding="utf-8",
    )
    return {"path": str(out_js), "scenes_exported": len(compact_scenes), "has_palette": bool(payload["palette"])}


def build_subagent_brief(
    ep_dir: Path,
    *,
    chapter: str = "",
    scene_ids: list[str] | None = None,
    write_markdown: bool = True,
) -> dict[str, Any]:
    """Compile a self-contained visual, narrative, timing, and technical packet for a subagent."""
    def _load(p: Path) -> dict[str, Any]:
        if not p.is_file():
            return {}
        try:
            d = json.loads(p.read_text(encoding="utf-8-sig"))
            return d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            return {}

    validation = validate_episode_plan(ep_dir)
    art = _load(ep_dir / "art_bible.json")
    story = _load(ep_dir / "storyboard.json")
    ledger = _load(ep_dir / "continuity_ledger.json")
    mode, all_scenes = extract_storyboard_scenes(story)

    target_scenes = list(all_scenes)
    if chapter and chapter not in ("main", "episode", "all"):
        by_ch = [s for s in target_scenes if str(s.get("chapter_id") or "") == chapter]
        if by_ch:
            target_scenes = by_ch
    if scene_ids:
        wanted = {s.strip() for s in scene_ids if s.strip()}
        target_scenes = [
            s for s in target_scenes
            if str(s.get("id") or s.get("scene_id") or "") in wanted
        ]

    # Gather real audio word cues relevant to target
    words_file = (
        (ep_dir / "audio" / f"{chapter}_words.json")
        if chapter and (ep_dir / "audio" / f"{chapter}_words.json").is_file()
        else (ep_dir / "audio" / "episode_words.json")
    )
    wdata = _load(words_file)
    cues = list(wdata.get("subtitles") or [])
    if target_scenes:
        starts = [float(s["start_sec"]) for s in target_scenes if isinstance(s.get("start_sec"), (int, float))]
        ends = [float(s["end_sec"]) for s in target_scenes if isinstance(s.get("end_sec"), (int, float))]
        if starts and ends:
            t0, t1 = min(starts), max(ends)
            cues = [
                c for c in cues
                if float(c.get("end_sec", 0)) >= t0 - 0.5 and float(c.get("start_sec", 0)) <= t1 + 0.5
            ]

    flow_dir = ep_dir / "flow_assets"
    flow_files = sorted(
        f.name for f in flow_dir.iterdir()
        if f.is_file() and f.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".mp4", ".webm"}
    ) if flow_dir.is_dir() else []

    brief = {
        "ok": True,
        "plan_validation": validation,
        "episode_dir": str(ep_dir),
        "target_chapter": chapter or "main",
        "composition_mode": mode,
        "art_bible": {
            "title": art.get("title") or ep_dir.name,
            "palette": art.get("palette") or {},
            "typography": art.get("typography") or {},
            "visual_world": art.get("visual_world") or art.get("aesthetic_direction") or "",
            "materials": art.get("materials") or {},
            "lighting": art.get("lighting") or {},
            "characters": art.get("characters") or [],
            "camera_grammar": art.get("camera_grammar") or {},
            "motion_rules": art.get("motion_rules") or {},
            "flow_layering_strategy": art.get("flow_layering_strategy") or "",
            "safe_zones": art.get("safe_zones") or {},
        },
        "continuity_ledger": {
            "recurring_entities": ledger.get("recurring_entities") or [],
            "chapter_bridges": ledger.get("chapter_bridges") or [],
            "visual_motifs": ledger.get("visual_motifs") or [],
        },
        "scenes": target_scenes,
        "audio_timing": {
            "source_file": str(words_file) if words_file.is_file() else "",
            "duration_sec": wdata.get("duration_sec") or wdata.get("total_duration_sec") or 0.0,
            "subtitle_cues_count": len(cues),
            "subtitle_cues": cues[:80],
        },
        "available_flow_assets": flow_files,
        "kit_globals": ["window.F13Cinema", "window.F13Motion", "window.F13Craft", "window.__F13_PLAN"],
    }

    if write_markdown:
        tag = re.sub(r"[^a-zA-Z0-9_-]+", "_", chapter or "main")
        md_path = ep_dir / "shared" / f"subagent_brief_{tag}.md"
        md_path.parent.mkdir(parents=True, exist_ok=True)
        lines = [
            f"# Brief de Ejecución — {brief['art_bible']['title']} ({tag})",
            "",
            f"- **Modo de composición:** `{mode}`",
            f"- **Validación del plan:** `{'OK' if validation['ok'] else 'INCOMPLETO'}`",
            f"- **Paleta:** `{json.dumps(brief['art_bible']['palette'], ensure_ascii=False)}`",
            f"- **Tipografía:** `{json.dumps(brief['art_bible']['typography'], ensure_ascii=False)}`",
            f"- **Mundo visual / iluminación:** {brief['art_bible']['visual_world']} | {json.dumps(brief['art_bible']['lighting'], ensure_ascii=False)}",
            f"- **Estrategia de capas Flow:** {brief['art_bible']['flow_layering_strategy'] or 'Separar capas cuando haya actuación o movimiento independiente; evitar placas planas para diálogo.'}",
            f"- **Assets Flow disponibles:** {', '.join(flow_files) if flow_files else '(ninguno)'}",
            "",
            "## Escenas asignadas",
        ]
        for idx, sc in enumerate(target_scenes, 1):
            sid = sc.get("id") or sc.get("scene_id") or f"s{idx:02d}"
            span = f"{sc.get('start_sec', '?')}s–{sc.get('end_sec', '?')}s"
            action = sc.get("action") or sc.get("visible_action") or sc.get("summary") or ""
            tools = sc.get("tools") or sc.get("visual_approach") or ""
            lines.append(f"- **{sid}** (`{span}`): {action} | Enfoque/herramientas: `{tools}` | Capas: `{sc.get('layering_mode', '')}`")
        if cues:
            lines.extend(["", "## Anclas de locución (subtítulos reales)"])
            for c in cues[:40]:
                lines.append(f"- `{c.get('start_sec', 0):.2f}s–{c.get('end_sec', 0):.2f}s`: {c.get('text', '')}")
        md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        brief["markdown_file"] = str(md_path)

    return brief


# ---------------------------------------------------------------------------
# 3. Music Source Calibration & Post-Ducking Audibility Verification
# ---------------------------------------------------------------------------

def measure_audio_rms_db(audio_path: Path, ffmpeg_exe: str, probe_sec: float = 20.0) -> float | None:
    """Measure integrated RMS dBFS of a music source file quickly via FFmpeg volumedetect."""
    try:
        proc = subprocess.run(
            [
                ffmpeg_exe, "-hide_banner", "-nostats",
                "-t", f"{probe_sec:.2f}", "-i", str(audio_path),
                "-af", "volumedetect", "-f", "null", "-",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            encoding="utf-8",
            errors="replace",
            timeout=30,
        )
        m = re.search(r"mean_volume:\s*([-+]?\d+(?:\.\d+)?)\s*dB", proc.stderr or "")
        if m:
            return float(m.group(1))
    except Exception:
        return None
    return None


def analyze_music_audibility(
    voice_wav: Path,
    music_ducked_wav: Path,
    *,
    voice_active_threshold_db: float = -45.0,
    window_sec: float = 1.0,
) -> dict[str, Any]:
    """Compare real post-ducking music RMS against voice RMS in aligned 1s windows."""
    if not voice_wav.is_file() or not music_ducked_wav.is_file():
        return {"measured": False, "reason": "missing_stem"}

    under_voice_music: list[float] = []
    under_voice_speech: list[float] = []
    in_pause_music: list[float] = []
    music_peaks: list[float] = []

    with wave.open(str(voice_wav), "rb") as vf, wave.open(str(music_ducked_wav), "rb") as mf:
        sr = vf.getframerate()
        n_frames = min(vf.getnframes(), mf.getnframes())
        step = max(1, int(round(sr * window_sec)))
        pos = 0
        while pos < n_frames:
            cnt = min(step, n_frames - pos)
            v_arr = np.frombuffer(vf.readframes(cnt), dtype="<i2").astype(np.float64)
            m_arr = np.frombuffer(mf.readframes(cnt), dtype="<i2").astype(np.float64)
            pos += cnt
            if v_arr.size == 0 or m_arr.size == 0:
                continue
            v_pow = float(np.dot(v_arr, v_arr)) / v_arr.size
            m_pow = float(np.dot(m_arr, m_arr)) / m_arr.size
            m_peak = float(np.max(np.abs(m_arr)))
            v_db = 10.0 * math.log10(v_pow / (32768.0 ** 2)) if v_pow > 1e-6 else -91.0
            m_db = 10.0 * math.log10(m_pow / (32768.0 ** 2)) if m_pow > 1e-6 else -91.0
            m_pk_db = 20.0 * math.log10(m_peak / 32768.0) if m_peak > 0 else -91.0
            # Only consider windows where music cue is actually active (> -78 dB)
            if m_db > -78.0:
                music_peaks.append(m_pk_db)
                if v_db > voice_active_threshold_db:
                    under_voice_music.append(m_db)
                    under_voice_speech.append(v_db)
                else:
                    in_pause_music.append(m_db)

    if not under_voice_music and not in_pause_music:
        return {
            "measured": True,
            "music_rms_under_voice_db": -91.0,
            "voice_rms_active_db": None,
            "music_to_voice_diff_db": None,
            "music_rms_in_pauses_db": -91.0,
            "music_peak_db": -91.0,
            "inaudible_music_risk": True,
            "masking_music_risk": False,
            "recommended_gain_delta_db": 18.0,
            "note": "La pista musical quedó prácticamente en silencio (< -78 dBFS) tras la mezcla/sidechain.",
        }

    m_uv = round(float(np.median(under_voice_music)), 1) if under_voice_music else None
    v_act = round(float(np.median(under_voice_speech)), 1) if under_voice_speech else None
    m_pause = round(float(np.median(in_pause_music)), 1) if in_pause_music else None
    m_peak = round(float(np.max(music_peaks)), 1) if music_peaks else -91.0
    diff = round(m_uv - v_act, 1) if (m_uv is not None and v_act is not None) else None

    inaudible = bool(
        (m_uv is not None and m_uv < -42.0)
        or (diff is not None and diff < -27.5)
        or (m_uv is None and m_pause is not None and m_pause < -38.0)
    )
    masking = bool(diff is not None and diff > -10.5)

    # Target under-voice bed around -21 dB relative to active speech (~ -36 dBFS under -15 dBFS voice)
    rec_delta = 0.0
    if inaudible and diff is not None:
        rec_delta = round(min(24.0, max(3.0, -21.0 - diff)), 1)
    elif masking and diff is not None:
        rec_delta = round(max(-16.0, -18.0 - diff), 1)

    return {
        "measured": True,
        "music_rms_under_voice_db": m_uv,
        "voice_rms_active_db": v_act,
        "music_to_voice_diff_db": diff,
        "music_rms_in_pauses_db": m_pause,
        "music_peak_db": m_peak,
        "windows_under_voice": len(under_voice_music),
        "windows_in_pauses": len(in_pause_music),
        "inaudible_music_risk": inaudible,
        "masking_music_risk": masking,
        "recommended_gain_delta_db": rec_delta,
        "note": (
            f"Música casi inaudible bajo voz ({m_uv} dBFS, diff {diff} dB). Subí gain_db ~+{rec_delta} dB o dejá gain_db omitido para auto-calibración."
            if inaudible
            else (
                f"Música compitiendo con voz (diff {diff} dB). Bajá gain_db ~{rec_delta} dB."
                if masking
                else "Presencia musical equilibrada y audible sin competir con la voz."
            )
        ),
    }


# ---------------------------------------------------------------------------
# 4. Functional Visual, Temporal & Storyboard-to-Code QA
# ---------------------------------------------------------------------------

def analyze_snapshots_motion(frame_paths: list[Path], timestamps: list[float] | None = None) -> dict[str, Any]:
    """Check snapshot PNGs for blank/black frames and pairwise pixel change (MAD)."""
    blank_frames: list[dict[str, Any]] = []
    pair_diffs: list[dict[str, Any]] = []
    prev_arr: np.ndarray | None = None
    prev_lbl = ""

    for idx, fp in enumerate(frame_paths):
        if not fp.is_file():
            continue
        ts = timestamps[idx] if (timestamps and idx < len(timestamps)) else None
        with Image.open(fp) as im:
            gray = np.asarray(im.convert("L").resize((320, 180), Image.Resampling.BILINEAR), dtype=np.float32)
        mean_l = round(float(gray.mean()), 2)
        std_l = round(float(gray.std()), 2)
        if mean_l < 6.0 or std_l < 2.5:
            blank_frames.append({"file": fp.name, "at_sec": ts, "mean_luma": mean_l, "std_luma": std_l})
        if prev_arr is not None:
            mad = round(float(np.mean(np.abs(gray - prev_arr))), 3)
            pair_diffs.append({
                "from": prev_lbl,
                "to": fp.name,
                "mad_0_255": mad,
                "nearly_identical": mad < 0.85,
            })
        prev_arr = gray
        prev_lbl = fp.name

    static_pairs = [p for p in pair_diffs if p["nearly_identical"]]
    return {
        "frames_analyzed": len(frame_paths),
        "blank_or_solid_frames": blank_frames,
        "pair_diffs": pair_diffs,
        "nearly_identical_pairs_count": len(static_pairs),
        "has_visual_defect_risk": bool(blank_frames or (len(pair_diffs) >= 2 and len(static_pairs) == len(pair_diffs))),
    }


def analyze_video_motion_and_continuity(
    video_mp4: Path,
    ffmpeg_exe: str,
    *,
    sample_fps: float = 2.0,
    still_threshold_mad: float = 1.2,
    still_min_sec: float = 3.5,
    storyboard_scenes: list[dict[str, Any]] | None = None,
    boundaries_sec: list[float] | None = None,
) -> dict[str, Any]:
    """Fast low-res temporal scan of an MP4 to detect stillness, blank frames & seam glitches."""
    if not video_mp4.is_file():
        return {"ok": False, "error": f"Video no encontrado: {video_mp4}"}

    w, h = 320, 180
    frame_bytes = w * h
    cmd = [
        ffmpeg_exe, "-hide_banner", "-loglevel", "error",
        "-i", str(video_mp4),
        "-vf", f"fps={sample_fps:.3f},scale={w}:{h},format=gray",
        "-f", "rawvideo", "-pix_fmt", "gray", "-",
    ]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=180)
    if proc.returncode != 0 or not proc.stdout:
        return {"ok": False, "error": (proc.stderr or b"").decode("utf-8", errors="replace")[-300:]}

    raw = proc.stdout
    n_frames = len(raw) // frame_bytes
    if n_frames < 2:
        return {"ok": False, "error": "Muy pocos fotogramas decodificados para análisis temporal."}

    frames = np.frombuffer(raw[: n_frames * frame_bytes], dtype=np.uint8).reshape((n_frames, h, w)).astype(np.float32)
    means = frames.mean(axis=(1, 2))
    stds = frames.std(axis=(1, 2))
    diffs = np.mean(np.abs(frames[1:] - frames[:-1]), axis=(1, 2))
    dt = 1.0 / sample_fps

    # 1) Blank / black / solid frames
    blank_frames: list[dict[str, Any]] = []
    for i in range(n_frames):
        if means[i] < 6.0 or stds[i] < 2.5:
            blank_frames.append({
                "at_sec": round(i * dt, 2),
                "mean_luma": round(float(means[i]), 2),
                "std_luma": round(float(stds[i]), 2),
            })

    # 2) Prolonged stillness spans (consecutive low-MAD intervals >= still_min_sec)
    intentional_windows: list[tuple[float, float]] = []
    for sc in storyboard_scenes or []:
        if sc.get("intentional_still"):
            s0 = sc.get("start_sec", sc.get("start"))
            s1 = sc.get("end_sec", sc.get("end"))
            if isinstance(s0, (int, float)) and isinstance(s1, (int, float)):
                intentional_windows.append((float(s0), float(s1)))

    still_spans: list[dict[str, Any]] = []
    unintentional_still_spans: list[dict[str, Any]] = []
    run_start: int | None = None
    for i, mad in enumerate(diffs):
        is_still = float(mad) < still_threshold_mad
        if is_still and run_start is None:
            run_start = i
        elif not is_still and run_start is not None:
            dur = (i - run_start) * dt
            if dur >= still_min_sec:
                s0 = round(run_start * dt, 2)
                s1 = round(i * dt, 2)
                is_int = any(a <= s0 + 0.5 and b >= s1 - 0.5 for a, b in intentional_windows)
                rec = {
                    "start_sec": s0,
                    "end_sec": s1,
                    "duration_sec": round(dur, 2),
                    "mean_mad": round(float(np.mean(diffs[run_start:i])), 3),
                    "intentional_still": is_int,
                }
                still_spans.append(rec)
                if not is_int:
                    unintentional_still_spans.append(rec)
            run_start = None
    if run_start is not None:
        dur = (len(diffs) - run_start) * dt
        if dur >= still_min_sec:
            s0 = round(run_start * dt, 2)
            s1 = round(len(diffs) * dt, 2)
            is_int = any(a <= s0 + 0.5 and b >= s1 - 0.5 for a, b in intentional_windows)
            rec = {
                "start_sec": s0,
                "end_sec": s1,
                "duration_sec": round(dur, 2),
                "mean_mad": round(float(np.mean(diffs[run_start:])), 3),
                "intentional_still": is_int,
            }
            still_spans.append(rec)
            if not is_int:
                unintentional_still_spans.append(rec)

    # 3) Chapter/transition seam continuity checks
    seam_issues: list[dict[str, Any]] = []
    for b in boundaries_sec or []:
        b_idx = int(round(float(b) * sample_fps))
        lo = max(0, b_idx - 1)
        hi = min(n_frames - 1, b_idx + 1)
        for k in range(lo, hi + 1):
            if means[k] < 7.0 or stds[k] < 3.0:
                seam_issues.append({
                    "boundary_sec": round(float(b), 2),
                    "at_sec": round(k * dt, 2),
                    "issue": "black_or_blank_frame_at_seam",
                    "mean_luma": round(float(means[k]), 2),
                })

    # Ignore normal 1-frame fade-in/out at very start (0.0s) or very end
    mid_blanks = [bf for bf in blank_frames if 0.6 < bf["at_sec"] < (n_frames * dt - 0.8)]

    return {
        "ok": True,
        "video": str(video_mp4),
        "sample_fps": sample_fps,
        "frames_sampled": n_frames,
        "duration_sampled_sec": round(n_frames * dt, 2),
        "motion_stats": {
            "mean_mad": round(float(np.mean(diffs)), 3),
            "p10_mad": round(float(np.percentile(diffs, 10)), 3),
            "p50_mad": round(float(np.percentile(diffs, 50)), 3),
            "p90_mad": round(float(np.percentile(diffs, 90)), 3),
            "static_frame_ratio": round(float(np.mean(diffs < still_threshold_mad)), 3),
        },
        "prolonged_stillness_spans": still_spans,
        "unintentional_stillness_count": len(unintentional_still_spans),
        "blank_frames_total": len(blank_frames),
        "mid_video_blank_frames": mid_blanks[:20],
        "seam_continuity_issues": seam_issues,
    }


def check_storyboard_composition_alignment(
    ep_dir: Path,
    source_dirs: list[Path] | None = None,
) -> dict[str, Any]:
    """Compare storyboard.json decisions against actual composition source files."""
    story_path = ep_dir / "storyboard.json"
    story: dict[str, Any] = {}
    if story_path.is_file():
        try:
            story = json.loads(story_path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            story = {}
    mode, scenes = extract_storyboard_scenes(story)

    if source_dirs is None:
        comp_root = ep_dir / "compositions"
        source_dirs = [d for d in sorted(comp_root.iterdir()) if d.is_dir()] if comp_root.is_dir() else []

    code_blob_parts: list[str] = []
    missing_assets: list[str] = []
    source_files_checked = 0

    for sdir in source_dirs:
        if not sdir.is_dir():
            continue
        for f in sorted(sdir.rglob("*")):
            if not f.is_file():
                continue
            rel = f.relative_to(sdir).as_posix()
            if any(p in {"assets", ".hyperframes", "node_modules"} for p in f.relative_to(sdir).parts):
                continue
            if f.suffix.lower() in {".html", ".js", ".mjs", ".css", ".tsx", ".ts"}:
                txt = f.read_text(encoding="utf-8-sig", errors="ignore")
                code_blob_parts.append(txt)
                source_files_checked += 1
                # Verify local relative ./assets/... references exist
                for m in re.finditer(r"""["'](\./assets/[^"'?#]+)["']""", txt):
                    ref = m.group(1)
                    if not (sdir / ref[2:]).is_file():
                        missing_assets.append(f"{sdir.name}: {ref}")

    code_blob = "\n".join(code_blob_parts)

    # Check scene ID coverage
    planned_ids = [str(s.get("id") or s.get("scene_id") or "").strip() for s in scenes if (s.get("id") or s.get("scene_id"))]
    missing_scene_ids = [sid for sid in planned_ids if sid and sid not in code_blob]

    # Check declared tools/libs coverage
    tool_patterns = {
        "three": r"three\.module|THREE\.",
        "matter": r"matter\.min|Matter\.",
        "rough": r"rough\.js|rough\.canvas|rough\.svg",
        "d3": r"d3\.min|\bd3\.",
        "p5": r"p5\.min|\bnew\s+p5\b",
        "splittext": r"SplitText",
        "morphsvg": r"MorphSVGPlugin",
        "drawsvg": r"DrawSVGPlugin",
        "motionpath": r"MotionPathPlugin",
        "physics2d": r"Physics2DPlugin",
        "flip": r"\bFlip\.",
        "f13craft": r"F13Craft|f13_craft",
        "f13motion": r"F13Motion|f13_motion",
    }
    declared_tools: set[str] = set()
    for sc in scenes:
        for k in ("tools", "tech_family", "libraries", "resources"):
            val = sc.get(k)
            if isinstance(val, list):
                declared_tools.update(str(v).strip().lower() for v in val if str(v).strip())
            elif isinstance(val, str) and val.strip():
                declared_tools.add(val.strip().lower())

    missing_declared_tools: list[str] = []
    for dt_name in sorted(declared_tools):
        for key, pat in tool_patterns.items():
            if key in dt_name.replace("-", "").replace("_", "").replace(".", ""):
                if not re.search(pat, code_blob, re.IGNORECASE):
                    missing_declared_tools.append(dt_name)
                break

    # Detect drawMediaShot overuse vs active craft/animation primitives
    draw_media_calls = len(re.findall(r"\bdrawMediaShot\s*\(", code_blob))
    active_craft_calls = len(re.findall(
        r"\b(drawCharacter|drawHand|drawFlowLayer|drawParallaxScene|createStage3D|drawWorldBox|"
        r"drawCurve|drawOrganicPoly|twoBone|WebGLRenderer|Matter\.|rough\.|MorphSVGPlugin|DrawSVGPlugin|SplitText)\b",
        code_blob,
    ))
    draw_media_overuse = bool(draw_media_calls >= 3 and active_craft_calls == 0)

    issues: list[str] = []
    if source_files_checked == 0:
        issues.append("No se encontraron archivos fuente en compositions/ para comparar contra storyboard.json.")
    if missing_assets:
        issues.append(f"Assets locales referenciados pero ausentes en disco: {', '.join(missing_assets[:8])}")
    if missing_declared_tools:
        issues.append(f"Herramientas declaradas en storyboard.json pero ausentes en el código: {', '.join(missing_declared_tools)}")
    if draw_media_overuse:
        issues.append(
            f"Dependencia excesiva de drawMediaShot ({draw_media_calls} llamadas sin capas activas, rigs, 3D ni dibujo craft)."
        )
    if planned_ids and len(missing_scene_ids) > max(1, len(planned_ids) // 2):
        issues.append(
            f"Baja correspondencia de IDs de escena entre storyboard y código ({len(planned_ids) - len(missing_scene_ids)}/{len(planned_ids)} presentes)."
        )

    return {
        "ok": len(issues) == 0,
        "composition_mode": mode,
        "source_files_checked": source_files_checked,
        "planned_scenes_count": len(scenes),
        "missing_scene_ids": missing_scene_ids[:12],
        "missing_declared_tools": missing_declared_tools,
        "missing_assets": missing_assets[:12],
        "draw_media_shot_calls": draw_media_calls,
        "active_craft_calls": active_craft_calls,
        "draw_media_overuse_risk": draw_media_overuse,
        "issues": issues,
    }


def sfx_diversity(events: list[dict[str, Any]]) -> dict[str, Any]:
    """Count resolved cues, including offsets. Only marked occurrences are exempt."""
    assets = [(str(e["asset"]).replace("\\", "/").casefold(), e.get("motif") is True)
              for e in events if isinstance(e, dict) and e.get("asset")]
    counts = Counter(name for name, _ in assets)
    unmarked = Counter(name for name, motif in assets if not motif)
    total = len(assets)
    return {
        "unique_sfx_assets": len(counts),
        "max_asset_share": max(counts.values()) / total if total else 0.0,
        "repeated_assets": {name: n for name, n in counts.items() if n > 1},
        "warnings": [
            f"SFX repetido {name} ({n}/{total} eventos sin motif). Variar el efecto o indicar el motivo intencional."
            for name, n in unmarked.items() if total >= 10 and (n > 3 or n * 4 > total)
        ],
    }


def run_episode_qa(
    ep_dir: Path,
    ffmpeg_exe: str,
    *,
    video_mp4: Path | None = None,
    source_dirs: list[Path] | None = None,
    sample_fps: float = 2.0,
    still_min_sec: float = 3.5,
) -> dict[str, Any]:
    """Run lightweight functional QA covering plan, alignment, motion/continuity & music audibility."""
    plan = validate_episode_plan(ep_dir)
    alignment = check_storyboard_composition_alignment(ep_dir, source_dirs=source_dirs)

    story_path = ep_dir / "storyboard.json"
    story = json.loads(story_path.read_text(encoding="utf-8-sig")) if story_path.is_file() else {}
    _, scenes = extract_storyboard_scenes(story)

    tech_path = ep_dir / "output" / "technical_report.json"
    boundaries: list[float] = []
    if tech_path.is_file():
        try:
            tech = json.loads(tech_path.read_text(encoding="utf-8-sig"))
            boundaries = list(tech.get("chapter_boundaries_sec") or [])
        except (OSError, ValueError):
            boundaries = []

    target_mp4 = video_mp4
    if target_mp4 is None:
        cand = ep_dir / "output" / "final_1080p.mp4"
        if cand.is_file():
            target_mp4 = cand

    motion: dict[str, Any] = {"skipped": True, "reason": "No hay MP4 especificado ni output/final_1080p.mp4."}
    if target_mp4 and target_mp4.is_file():
        motion = analyze_video_motion_and_continuity(
            target_mp4,
            ffmpeg_exe,
            sample_fps=sample_fps,
            still_min_sec=still_min_sec,
            storyboard_scenes=scenes,
            boundaries_sec=boundaries,
        )

    # Audio & music audibility review from audio_mix_report.json
    mix_path = ep_dir / "output" / "audio_mix_report.json"
    audio_check: dict[str, Any] = {"present": False}
    audio_issues: list[str] = []
    if mix_path.is_file():
        try:
            mix = json.loads(mix_path.read_text(encoding="utf-8-sig"))
            ma = mix.get("music_audibility") or {}
            diversity = mix.get("sfx_diversity") or sfx_diversity(mix.get("sfx_events") or [])
            audio_issues.extend(diversity.get("warnings", []))
            voice_l = ((mix.get("stems") or {}).get("voice_master") or {}).get("loudness") or {}
            audio_check = {
                "present": True,
                "music_enabled": bool(mix.get("music_enabled", False)),
                "music_audibility": ma,
                "sfx_diversity": diversity,
                "silent_sfx_ids": mix.get("silent_sfx_ids") or [],
                "abnormal_voice_silences": voice_l.get("abnormal_silences") or [],
            }
            if mix.get("music_enabled") and not ma.get("measured"):
                audio_issues.append("audio_mix_report.json tiene música activada pero sin medición real de audibilidad post-ducking (re-ejecutá mix-audio).")
            elif ma.get("inaudible_music_risk"):
                audio_issues.append(str(ma.get("note") or "Música de fondo casi inaudible después de la mezcla."))
            elif ma.get("masking_music_risk"):
                audio_issues.append(str(ma.get("note") or "Música compitiendo con la voz."))
            if mix.get("silent_sfx_ids"):
                audio_issues.append(f"SFX inaudibles: {', '.join(mix['silent_sfx_ids'])}")
            if voice_l.get("abnormal_silences"):
                audio_issues.append(f"Silencios vocales anormales detectados: {len(voice_l['abnormal_silences'])}")
        except (OSError, ValueError):
            audio_issues.append("audio_mix_report.json corrupto o ilegible.")

    findings: list[dict[str, str]] = []
    for msg in plan.get("blocking_issues") or []:
        findings.append({"severity": "grave", "area": "plan", "detail": msg})
    for msg in plan.get("warnings") or []:
        findings.append({"severity": "perceptible", "area": "plan", "detail": msg})
    for msg in alignment.get("issues") or []:
        findings.append({"severity": "perceptible", "area": "storyboard_vs_code", "detail": msg})
    if not motion.get("skipped") and motion.get("ok"):
        if motion.get("unintentional_stillness_count", 0) > 0:
            spans_txt = ", ".join(
                f"{s['start_sec']}–{s['end_sec']}s ({s['duration_sec']}s)"
                for s in motion["prolonged_stillness_spans"]
                if not s.get("intentional_still")
            )
            findings.append({
                "severity": "perceptible",
                "area": "motion",
                "detail": f"Inmovilidad prolongada no marcada como intencional: {spans_txt}",
            })
        if motion.get("mid_video_blank_frames"):
            ts_txt = ", ".join(f"{b['at_sec']}s" for b in motion["mid_video_blank_frames"][:6])
            findings.append({
                "severity": "grave",
                "area": "continuity",
                "detail": f"Fotogramas negros o vacíos en medio del video: {ts_txt}",
            })
        if motion.get("seam_continuity_issues"):
            ts_txt = ", ".join(f"{s['at_sec']}s" for s in motion["seam_continuity_issues"][:6])
            findings.append({
                "severity": "grave",
                "area": "continuity",
                "detail": f"Cortes negros o saltos en uniones de capítulo: {ts_txt}",
            })
    for msg in audio_issues:
        sev = "grave" if ("inaudible" in msg.lower() or "corrupto" in msg.lower()) else "perceptible"
        findings.append({"severity": sev, "area": "audio", "detail": msg})

    grave_count = sum(1 for f in findings if f["severity"] == "grave")
    perceptible_count = sum(1 for f in findings if f["severity"] == "perceptible")

    return {
        "ok": grave_count == 0,
        "episode_dir": str(ep_dir),
        "grave_count": grave_count,
        "perceptible_count": perceptible_count,
        "findings": findings,
        "plan_check": plan,
        "alignment_check": alignment,
        "motion_check": motion,
        "audio_check": audio_check,
        "automated_entertainment_score": None,
        "requires_human_perception": True,
        "note": "Las métricas automáticas detectan defectos estructurales, temporales y de mezcla; no miden por sí solas el entretenimiento ni sustituyen la revisión humana.",
    }
