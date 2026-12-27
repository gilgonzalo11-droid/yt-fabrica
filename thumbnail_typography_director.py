"""Fábrica 13 — Cinematic Art-Direction & 3D Material Typography Engine for YouTube Thumbnails.

Standalone, reusable typography art-direction and rendering engine built on Pillow + NumPy
(zero external API calls, zero paid credits, zero new dependencies).

Capabilities:
1. Narrative & Image-Aware Typography Direction (`plan_cinematic_typography`):
   - Analyzes episode topic, dominant emotion, narrative conflict, title/overlay power words,
     Trio characters & scene objects, extracted image color palette / light sources,
     detected face/eye/object avoidance maps, negative space, and mobile legibility budgets.
   - Selects a tailored art-direction plan across 6 combinable style profiles (plus custom hybrids):
       * HORROR_MISTERIO
       * PSICOLOGIA_CONFLICTO_MENTAL
       * URGENCIA_ATENCION
       * DISCIPLINA_MOTIVACION
       * CIENCIA_CURIOSIDAD
       * TRISTEZA_NOSTALGIA
2. True Material & 3D Letter Rendering (`render_cinematic_typography`):
   - 2x supersampled glyph synthesis with real Sobel-normal Blinn-Phong 3D bevel & specular sheen
   - Directional shaded 3D solid extrusion walls with ambient-occlusion crease
   - Procedural materials (`molten_gold_chrome`, `brushed_titanium`, `frosted_holo_glass`,
     `cracked_obsidian`, `shattered_glass`, `fractured_chrome`, `weathered_stone`)
   - Custom multi-stop gradients + scene bounce lighting (e.g. smartphone magenta-cyan bounce)
   - Multi-layer cast shadows & organic atmospheric depth separation (zero generic flat boxes/underlines)
   - Variable strokes, controlled perspective warps, per-letter chaos jitter, fracture cracks
     & detached pixel shards, controlled optical slice-glitch, RGB chromatic split, double-exposure
     ghost echo, wet horror drips, integrated particles/sparks/light filaments, and subtle
     foreground depth occlusion (while strictly keeping faces and eyes 100% clear).
3. Anti-Gaming 8-Axis Evaluator (`evaluate_cinematic_thumbnail`, `evaluate_cinematic_suite`):
   - Scores: impacto_visual, legibilidad_movil, jerarquia_tipografica, integracion_texto_imagen,
     coherencia_tema, diferenciacion_variantes, claridad_mensaje, calidad_ejecucion.
   - Explicitly prevents flat/generic giant text from scoring high.
"""

from __future__ import annotations

import hashlib
import math
import os
import re
import unicodedata
from typing import Any

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

THUMB_WIDTH = 1280
THUMB_HEIGHT = 720
THUMB_FORMAT = "PNG"
ENGINE_VERSION = "f13_cinematic_typography_v2"

# -------------------- 1. Font Registry (Zero-Install System Fonts) --------------------

_WIN_FONT_DIR = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")

FONT_CATALOG: dict[str, list[str]] = {
    "heavy_block": ["ariblk.ttf", "seguibl.ttf", "impact.ttf", "arialbd.ttf"],
    "heavy_italic": ["seguibli.ttf", "arialbi.ttf", "georgiab.ttf", "ariblk.ttf"],
    "condensed_poster": ["impact.ttf", "bahnschrift.ttf", "ariblk.ttf", "arialbd.ttf"],
    "precision_tech": ["bahnschrift.ttf", "seguibl.ttf", "trebucbd.ttf", "arialbd.ttf"],
    "editorial_serif": ["georgiab.ttf", "cambriab.ttf", "constanb.ttf", "timesbd.ttf"],
    "dramatic_serif_italic": ["georgiaz.ttf", "cambriaz.ttf", "constanz.ttf", "georgiab.ttf"],
    "modern_grotesk": ["framd.ttf", "seguibl.ttf", "verdanab.ttf", "arialbd.ttf"],
    "glitch_mono": ["consolab.ttf", "ariblk.ttf", "bahnschrift.ttf", "courbd.ttf"],
    "scratch_hand": ["segoescb.ttf", "Inkfree.ttf", "mvboli.ttf", "georgiab.ttf"],
    "receipt_mono": ["consolab.ttf", "courbd.ttf", "bahnschrift.ttf", "ariblk.ttf"],
}


def resolve_font_path(family_key: str) -> str:
    """Resolve the best available local TTF/TTC path for a semantic typography family."""
    candidates = FONT_CATALOG.get(family_key, FONT_CATALOG["heavy_block"])
    for fname in candidates:
        p = os.path.join(_WIN_FONT_DIR, fname)
        if os.path.isfile(p):
            return p
    for fallback in ("ariblk.ttf", "seguibl.ttf", "impact.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"):
        p = os.path.join(_WIN_FONT_DIR, fallback)
        if os.path.isfile(p):
            return p
    return ""


def load_font(family_key: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Load a TrueType font safely for the requested semantic family and pixel size."""
    sz = max(12, int(round(size)))
    path = resolve_font_path(family_key)
    if path:
        try:
            font = ImageFont.truetype(path, sz)
            # If variable font (Bahnschrift), select bold condensed/heavy variation when supported
            if os.path.basename(path).lower() == "bahnschrift.ttf":
                try:
                    font.set_variation_by_axes([700, 88])
                except Exception:
                    pass
            return font
        except Exception:
            pass
    return ImageFont.load_default()


# -------------------- 2. Six Combinable Style Profiles --------------------

STYLE_PROFILES: dict[str, dict[str, Any]] = {
    "HORROR_MISTERIO": {
        "id": "HORROR_MISTERIO",
        "label": "Horror / Misterio",
        "font_dominant": "editorial_serif",
        "font_complement": "modern_grotesk",
        "material": "cracked_obsidian",
        "gradient_stops": [(255, 224, 210), (225, 42, 54), (92, 10, 26)],
        "extrusion_rgb_near": (68, 10, 22),
        "extrusion_rgb_far": (14, 3, 8),
        "rim_glow_rgb": (255, 58, 42),
        "bounce_rgb": (157, 78, 221),
        "extrusion_depth": 18,
        "extrusion_vec": (0.28, 0.96),
        "bevel_strength": 3.0,
        "shininess": 24.0,
        "tilt_deg": -2.5,
        "perspective_skew": 0.04,
        "treatments": ["extrusion_3d", "bevel_relief", "cracks", "melt_drips", "edge_roughen", "multilayer_shadow", "embers"],
        "particle_motif": "crimson_embers",
        "keywords": ("miedo", "terror", "oscuro", "oscuridad", "sombra", "secreto", "misterio", "pesadilla", "peligro", "oculto", "trampa", "silencio", "noche", "veneno", "maldito"),
    },
    "PSICOLOGIA_CONFLICTO_MENTAL": {
        "id": "PSICOLOGIA_CONFLICTO_MENTAL",
        "label": "Psicología / Conflicto Mental",
        "font_dominant": "heavy_block",
        "font_complement": "precision_tech",
        "material": "shattered_glass",
        "gradient_stops": [(242, 253, 255), (128, 232, 255), (34, 128, 168)],
        "extrusion_rgb_near": (26, 72, 98),
        "extrusion_rgb_far": (8, 18, 30),
        "rim_glow_rgb": (0, 245, 212),
        "bounce_rgb": (255, 198, 48),
        "extrusion_depth": 16,
        "extrusion_vec": (0.42, 0.88),
        "bevel_strength": 3.4,
        "shininess": 46.0,
        "tilt_deg": 0.0,
        "perspective_skew": 0.05,
        "treatments": ["extrusion_3d", "bevel_relief", "slice_glitch", "rgb_split", "crystal_cracks", "detached_shards", "ghost_echo", "multilayer_shadow"],
        "particle_motif": "glass_splinters",
        "keywords": ("residuo", "mental", "mente", "cerebro", "ansiedad", "estres", "caos", "roto", "fragment", "distorsion", "conflicto", "sabotaje", "pensar", "sobrepensar", "bloqueo", "culpa", "agotado", "ruido", "psicologia", "dopamina", "atencion"),
    },
    "URGENCIA_ATENCION": {
        "id": "URGENCIA_ATENCION",
        "label": "Urgencia / Atención",
        "font_dominant": "heavy_italic",
        "font_complement": "heavy_italic",
        "material": "molten_gold_chrome",
        "gradient_stops": [(255, 250, 224), (255, 212, 28), (236, 122, 8)],
        "extrusion_rgb_near": (132, 48, 24),
        "extrusion_rgb_far": (24, 8, 36),
        "rim_glow_rgb": (176, 92, 255),
        "bounce_rgb": (162, 84, 255),
        "extrusion_depth": 22,
        "extrusion_vec": (-0.36, 0.94),
        "bevel_strength": 3.8,
        "shininess": 52.0,
        "tilt_deg": -5.5,
        "perspective_skew": 0.08,
        "treatments": ["extrusion_3d", "bevel_relief", "scene_bounce_light", "kinetic_streaks", "perspective_tilt", "multilayer_shadow", "electric_sparks"],
        "particle_motif": "electric_siphon",
        "keywords": ("roba", "foco", "urgente", "ya", "ahora", "frena", "detene", "peligro", "celular", "pantalla", "impulso", "secuestro", "alerta", "pierdes", "perdes", "tiempo", "minutos", "concentrarte", "distraccion"),
    },
    "DISCIPLINA_MOTIVACION": {
        "id": "DISCIPLINA_MOTIVACION",
        "label": "Disciplina / Motivación",
        "font_dominant": "heavy_block",
        "font_complement": "precision_tech",
        "material": "brushed_titanium",
        "gradient_stops": [(245, 252, 255), (174, 214, 226), (76, 114, 134)],
        "extrusion_rgb_near": (42, 62, 76),
        "extrusion_rgb_far": (12, 18, 26),
        "rim_glow_rgb": (0, 245, 212),
        "bounce_rgb": (0, 230, 200),
        "extrusion_depth": 20,
        "extrusion_vec": (0.22, 0.96),
        "bevel_strength": 3.6,
        "shininess": 60.0,
        "tilt_deg": 0.0,
        "perspective_skew": 0.02,
        "treatments": ["extrusion_3d", "bevel_relief", "brushed_metal_texture", "specular_sweep", "micro_grunge", "multilayer_shadow"],
        "particle_motif": "precision_glints",
        "keywords": ("disciplina", "habito", "habitos", "fuerza", "constancia", "rutina", "ganar", "voluntad", "calma", "orden", "bloque", "limpio", "control", "enfocar", "entrenar", "reinicia", "acero"),
    },
    "CIENCIA_CURIOSIDAD": {
        "id": "CIENCIA_CURIOSIDAD",
        "label": "Ciencia / Curiosidad",
        "font_dominant": "precision_tech",
        "font_complement": "modern_grotesk",
        "material": "frosted_holo_glass",
        "gradient_stops": [(244, 255, 254), (118, 250, 232), (0, 178, 172)],
        "extrusion_rgb_near": (18, 108, 116),
        "extrusion_rgb_far": (6, 26, 36),
        "rim_glow_rgb": (0, 245, 212),
        "bounce_rgb": (96, 192, 255),
        "extrusion_depth": 14,
        "extrusion_vec": (0.18, 0.94),
        "bevel_strength": 3.2,
        "shininess": 68.0,
        "tilt_deg": 0.0,
        "perspective_skew": 0.03,
        "treatments": ["extrusion_3d", "bevel_relief", "frosted_glass", "specular_sweep", "hologram_scanlines", "multilayer_shadow"],
        "particle_motif": "bokeh_motes",
        "keywords": ("ciencia", "estudio", "neurona", "efecto", "experimento", "descubri", "por que", "mecanismo", "curiosidad", "datos", "memoria", "fisica", "biologia", "ciclo", "circuito"),
    },
    "TRISTEZA_NOSTALGIA": {
        "id": "TRISTEZA_NOSTALGIA",
        "label": "Tristeza / Nostalgia",
        "font_dominant": "editorial_serif",
        "font_complement": "dramatic_serif_italic",
        "material": "weathered_stone",
        "gradient_stops": [(244, 236, 224), (198, 182, 162), (116, 106, 98)],
        "extrusion_rgb_near": (58, 52, 50),
        "extrusion_rgb_far": (18, 16, 20),
        "rim_glow_rgb": (230, 184, 134),
        "bounce_rgb": (118, 142, 176),
        "extrusion_depth": 10,
        "extrusion_vec": (0.15, 0.95),
        "bevel_strength": 2.2,
        "shininess": 18.0,
        "tilt_deg": 0.0,
        "perspective_skew": 0.0,
        "treatments": ["extrusion_3d", "bevel_relief", "micro_grunge", "selective_edge_softness", "multilayer_shadow"],
        "particle_motif": "soft_dust_bokeh",
        "keywords": ("tristeza", "nostalgia", "soledad", "vacio", "perder", "antes", "recuerdo", "duelo", "melancolia", "cansado", "llorar", "herida", "pasado", "ausencia", "lento"),
    },
}

_BANNED_GENERIC_PHRASES: frozenset[str] = frozenset({
    "NO ES FLOJERA", "NO ES PEREZA", "LA TRAMPA", "EL SECRETO", "MIRA ESTO",
    "CAMBIA TU VIDA", "NADIE TE DICE", "HAZ ESTO", "TE SABOTEA", "EL ERROR REAL",
    "LA GRAN MENTIRA",
})


def _norm_text(s: str) -> str:
    txt = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", txt).strip().lower()


def _hex_to_rgb(hx: str, default: tuple[int, int, int] = (255, 212, 0)) -> tuple[int, int, int]:
    s = str(hx or "").strip().lstrip("#")
    if len(s) == 6:
        try:
            return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
        except ValueError:
            pass
    return default


def _rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return "#{:02X}{:02X}{:02X}".format(
        max(0, min(255, int(rgb[0]))),
        max(0, min(255, int(rgb[1]))),
        max(0, min(255, int(rgb[2]))),
    )


def _clamp_rgb(rgb: tuple[float, float, float]) -> tuple[int, int, int]:
    return (
        max(0, min(255, int(round(rgb[0])))),
        max(0, min(255, int(round(rgb[1])))),
        max(0, min(255, int(round(rgb[2])))),
    )


def _deterministic_seed(*parts: Any) -> int:
    h = hashlib.sha256("|".join(str(p) for p in parts).encode("utf-8")).hexdigest()
    return int(h[:8], 16)


# -------------------- 3. Image-Aware Spatial, Palette & Face Analyzer --------------------

def _largest_component_bbox(mask: np.ndarray, min_pixels: int = 1200) -> tuple[int, int, int, int] | None:
    """Compute robust percentile bounding box of a binary foreground mask."""
    ys, xs = np.where(mask)
    if len(xs) < min_pixels:
        return None
    x0 = int(np.percentile(xs, 3))
    x1 = int(np.percentile(xs, 97))
    y0 = int(np.percentile(ys, 3))
    y1 = int(np.percentile(ys, 97))
    return (x0, y0, x1, y1)


def _detect_diagonal_beam(rgb_arr: np.ndarray) -> dict[str, Any]:
    """Detect whether the image contains a bright diagonal divider beam (like split-duel compositions)."""
    h, w, _ = rgb_arr.shape
    # Sample very bright cyan/white pixels near central band (x in 35%..68%)
    lum = 0.299 * rgb_arr[:, :, 0] + 0.587 * rgb_arr[:, :, 1] + 0.114 * rgb_arr[:, :, 2]
    band = np.zeros((h, w), dtype=bool)
    band[:, int(w * 0.34):int(w * 0.68)] = True
    bright = band & (lum > 228.0) & (rgb_arr[:, :, 2] > 215.0)
    ys, xs = np.where(bright)
    if len(xs) < 900:
        return {"detected": False}
    y_span = int(ys.max() - ys.min())
    if y_span < int(h * 0.62):
        return {"detected": False}
    # Fit x = m*y + b
    m, b = np.polyfit(ys.astype(np.float64), xs.astype(np.float64), 1)
    pred_x = m * ys + b
    resid = float(np.mean(np.abs(xs - pred_x)))
    if resid > 42.0:
        return {"detected": False}
    x_top = int(max(0, min(w - 1, round(b))))
    x_bot = int(max(0, min(w - 1, round(m * (h - 1) + b))))
    # Build thin luminous beam mask for subtle foreground depth occlusion
    yy, xx = np.mgrid[0:h, 0:w]
    dist = np.abs(xx - (m * yy + b))
    beam_mask = (dist <= 18.0) & (lum > 185.0)
    return {
        "detected": True,
        "x_top": x_top,
        "x_bot": x_bot,
        "slope_dx_dy": round(float(m), 4),
        "residual_px": round(resid, 2),
        "beam_mask": beam_mask,
    }


def _connected_components_160x90(mask_small: np.ndarray, min_cells: int = 24) -> list[dict[str, Any]]:
    """Fast pure-NumPy/Python 4-connected components on a 160x90 grid (avoids warm walls hijacking face medians)."""
    h, w = mask_small.shape
    visited = np.zeros((h, w), dtype=bool)
    ys_all, xs_all = np.where(mask_small)
    if len(xs_all) < min_cells:
        return []
    comps: list[dict[str, Any]] = []
    for sy, sx in zip(ys_all.tolist(), xs_all.tolist()):
        if visited[sy, sx]:
            continue
        stack = [(sy, sx)]
        visited[sy, sx] = True
        pts_y: list[int] = []
        pts_x: list[int] = []
        while stack:
            cy, cx = stack.pop()
            pts_y.append(cy)
            pts_x.append(cx)
            if cy > 0 and mask_small[cy - 1, cx] and not visited[cy - 1, cx]:
                visited[cy - 1, cx] = True
                stack.append((cy - 1, cx))
            if cy + 1 < h and mask_small[cy + 1, cx] and not visited[cy + 1, cx]:
                visited[cy + 1, cx] = True
                stack.append((cy + 1, cx))
            if cx > 0 and mask_small[cy, cx - 1] and not visited[cy, cx - 1]:
                visited[cy, cx - 1] = True
                stack.append((cy, cx - 1))
            if cx + 1 < w and mask_small[cy, cx + 1] and not visited[cy, cx + 1]:
                visited[cy, cx + 1] = True
                stack.append((cy, cx + 1))
        if len(pts_x) >= min_cells:
            arr_x = np.asarray(pts_x, dtype=np.int32)
            arr_y = np.asarray(pts_y, dtype=np.int32)
            comps.append({
                "xs": arr_x,
                "ys": arr_y,
                "area": len(pts_x),
                "x0": int(arr_x.min()),
                "x1": int(arr_x.max()) + 1,
                "y0": int(arr_y.min()),
                "y1": int(arr_y.max()) + 1,
            })
    return comps


def analyze_image_for_typography(base_image: Image.Image) -> dict[str, Any]:
    """Extract palette, light sources, Trio character/face safety zones, negative space, and depth masks."""
    rgb_im = ImageOps.fit(
        base_image.convert("RGB"),
        (THUMB_WIDTH, THUMB_HEIGHT),
        method=Image.Resampling.LANCZOS,
        centering=(0.5, 0.22),
    )
    arr = np.asarray(rgb_im, dtype=np.float32)
    hsv = np.asarray(rgb_im.convert("HSV"), dtype=np.float32)
    H, S, V = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]

    # 1. Detect Trio character heads using connected components (prevents café windows/walls hijacking face boxes!)
    small_rgb = rgb_im.resize((160, 90), Image.Resampling.BILINEAR)
    s_arr = np.asarray(small_rgb, dtype=np.float32)
    s_hsv = np.asarray(small_rgb.convert("HSV"), dtype=np.float32)
    sH, sS, sV = s_hsv[:, :, 0], s_hsv[:, :, 1], s_hsv[:, :, 2]
    s_lum = 0.299 * s_arr[:, :, 0] + 0.587 * s_arr[:, :, 1] + 0.114 * s_arr[:, :, 2]
    s_gx = np.abs(np.diff(s_lum, axis=1, prepend=s_lum[:, :1]))
    s_gy = np.abs(np.diff(s_lum, axis=0, prepend=s_lum[:1, :]))
    s_edge = s_gx + s_gy

    upper_s = np.zeros((90, 160), dtype=bool)
    upper_s[:70, :] = True

    yellow_s = upper_s & (sH >= 18) & (sH <= 44) & (sS >= 95) & (sV >= 85)
    violet_s = upper_s & (sH >= 180) & (sH <= 224) & (sS >= 70) & (sV >= 65)
    teal_s = upper_s & (sH >= 106) & (sH <= 142) & (sS >= 65) & (sV >= 80)

    detected_faces: list[dict[str, Any]] = []
    for role, mask_s, col_name in (
        ("EL_AHORA", yellow_s, "yellow"),
        ("EL_MANANA", violet_s, "violet"),
        ("EL_HOY", teal_s, "teal"),
    ):
        comps = _connected_components_160x90(mask_s, min_cells=22)
        scored_candidates: list[tuple[float, dict[str, Any]]] = []
        for comp in comps:
            cx0, cy0, cx1, cy1 = comp["x0"], comp["y0"], comp["x1"], comp["y1"]
            gw, gh = max(1, cx1 - cx0), max(1, cy1 - cy0)
            # Reject wide flat background washes (> 42% frame width) or tiny slivers
            if gw > 68 or gh < 7 or gw < 5:
                continue
            # If component includes full torso/legs, isolate upper head segment cleanly
            head_y1 = cy1
            if gh > gw * 1.45 and gh > 24:
                head_y1 = min(cy1, cy0 + max(14, int(round(gw * 1.25))))
            # Compute head crop bounds inside the component
            in_head = comp["ys"] < head_y1
            hxs = comp["xs"][in_head]
            hys = comp["ys"][in_head]
            if len(hxs) < 18:
                continue
            hx0, hx1 = int(np.percentile(hxs, 2)), int(np.percentile(hxs, 98)) + 1
            hy0, hy1 = int(np.percentile(hys, 2)), int(np.percentile(hys, 98)) + 1
            hw, hh = max(1, hx1 - hx0), max(1, hy1 - hy0)
            aspect = hw / float(hh)
            if aspect < 0.38 or aspect > 2.1:
                continue
            # Measure compactness (oval head ~0.55..0.92) & internal facial contrast (eyes/brows/mouth)
            fill = len(hxs) / float(max(1, hw * hh))
            if fill < 0.30:
                continue
            crop_edge = float(np.mean(s_edge[hy0:hy1, hx0:hx1]))
            crop_sat = float(np.mean(sS[hy0:hy1, hx0:hx1]))
            # Penalize warm background walls/windows flush against far left/right border with low facial detail
            edge_touch_penalty = 0.0
            if (hx0 <= 2 or hx1 >= 158) and (hy0 <= 2 or gh > 42):
                edge_touch_penalty = 45.0
            if role == "EL_AHORA" and crop_sat < 128.0:
                # Warm cafe tungsten glass/wood is usually lower saturation than EL_AHORA's vivid #FFD60A yellow skin
                edge_touch_penalty += 28.0
            # Facial score favors compact oval head shapes with vivid character color & facial edges
            aspect_score = max(0.0, 25.0 - abs(aspect - 0.82) * 28.0)
            size_score = min(32.0, math.sqrt(float(len(hxs))) * 1.9)
            detail_score = min(28.0, crop_edge * 0.95)
            sat_score = min(24.0, (crop_sat / 255.0) * 24.0)
            head_score = aspect_score + size_score + detail_score + sat_score - edge_touch_penalty
            if head_score < 26.0:
                continue
            x0 = max(0, min(THUMB_WIDTH - 1, hx0 * 8))
            y0 = max(0, min(THUMB_HEIGHT - 1, hy0 * 8))
            x1 = max(x0 + 8, min(THUMB_WIDTH, hx1 * 8))
            y1 = max(y0 + 8, min(THUMB_HEIGHT, hy1 * 8))
            bw, bh = max(1, x1 - x0), max(1, y1 - y0)
            if bw > 520 or bh < 64:
                continue
            eye_box = [
                max(0, x0 + int(bw * 0.08)),
                max(0, y0 + int(bh * 0.22)),
                min(THUMB_WIDTH, x1 - int(bw * 0.08)),
                min(THUMB_HEIGHT, y0 + int(bh * 0.78)),
            ]
            scored_candidates.append((head_score, {
                "role": role,
                "color": col_name,
                "head_bbox": [x0, y0, x1, y1],
                "eye_face_bbox": eye_box,
                "center_x": int((x0 + x1) // 2),
                "center_y": int((y0 + y1) // 2),
                "pixels": int(len(hxs) * 64),
                "confidence_score": round(head_score, 1),
            }))
        if scored_candidates:
            scored_candidates.sort(key=lambda kv: -kv[0])
            best_score, best_face = scored_candidates[0]
            detected_faces.append(best_face)
            # Keep a second distinct face of the same color only if very high confidence & interior (never a top border trim)
            for sc2, f2 in scored_candidates[1:3]:
                if sc2 >= max(58.0, best_score * 0.86) and f2["head_bbox"][1] >= 24 and abs(f2["center_x"] - best_face["center_x"]) > 180:
                    detected_faces.append(f2)

    # 2. Detect bright scene light sources by quadrant (for realistic bounce & rim lighting!)
    def _quadrant_accent(x0: int, y0: int, x1: int, y1: int) -> dict[str, Any]:
        sub_rgb = arr[y0:y1, x0:x1]
        sub_s = S[y0:y1, x0:x1]
        sub_v = V[y0:y1, x0:x1]
        vivid = (sub_s > 95) & (sub_v > 110)
        if int(np.sum(vivid)) > 250:
            mean_c = np.mean(sub_rgb[vivid], axis=0)
            rgb_t = _clamp_rgb((float(mean_c[0]), float(mean_c[1]), float(mean_c[2])))
            ratio = float(np.mean(vivid))
        else:
            mean_c = np.mean(sub_rgb, axis=(0, 1))
            rgb_t = _clamp_rgb((float(mean_c[0]), float(mean_c[1]), float(mean_c[2])))
            ratio = 0.0
        return {
            "rgb": rgb_t,
            "hex": _rgb_to_hex(rgb_t),
            "mean_lum": round(float(np.mean(lum[y0:y1, x0:x1])), 1),
            "vivid_ratio": round(ratio, 4),
        }

    quads = {
        "top_left": _quadrant_accent(0, 0, 640, 360),
        "top_right": _quadrant_accent(640, 0, 1280, 360),
        "bottom_left": _quadrant_accent(0, 360, 640, 720),
        "bottom_right": _quadrant_accent(640, 360, 1280, 720),
        "left_half": _quadrant_accent(0, 0, 620, 720),
        "right_half": _quadrant_accent(660, 0, 1280, 720),
    }

    # 3. Detect neon/screen glow ONLY if cool electric cyan/violet glow exists (never warm wood/cafe tungsten!)
    sub_h = H[340:700, 700:1180]
    sub_s = S[340:700, 700:1180]
    sub_v = V[340:700, 700:1180]
    br_glow_mask = ((sub_h >= 120) & (sub_h <= 228)) & (sub_s > 135) & (sub_v > 155)
    phone_glow_detected = int(np.sum(br_glow_mask)) > 2600
    phone_glow_rgb = (176, 92, 255)
    phone_glow_center = (935, 535)
    if phone_glow_detected:
        pys, pxs = np.where(br_glow_mask)
        phone_glow_center = (int(700 + np.median(pxs)), int(340 + np.median(pys)))
        pg_c = np.mean(arr[340:700, 700:1180][br_glow_mask], axis=0)
        phone_glow_rgb = _clamp_rgb((float(pg_c[0]), float(pg_c[1]), float(pg_c[2])))

    # 4. Detect split-screen diagonal divider
    beam = _detect_diagonal_beam(arr)

    # 5. Compute negative-space scores for key candidate placement zones (polarity-neutral: works on dark AND bright!)
    def _zone_openness(x0: int, y0: int, x1: int, y1: int) -> dict[str, Any]:
        patch_lum = lum[y0:y1, x0:x1]
        gx = np.abs(np.diff(patch_lum, axis=1))
        gy = np.abs(np.diff(patch_lum, axis=0))
        detail = float(np.mean(gx[:, :]) + np.mean(gy[:, :]))
        mean_l = float(np.mean(patch_lum))
        lum_std = float(np.std(patch_lum))
        dark_frac = float(np.mean(patch_lum < 58.0))
        bright_frac = float(np.mean(patch_lum > 195.0))
        uniform_bg_bonus = max(dark_frac, bright_frac) * 18.0
        # Check face intersection
        face_overlap = 0.0
        z_area = max(1, (x1 - x0) * (y1 - y0))
        for f in detected_faces:
            fx0, fy0, fx1, fy1 = f["head_bbox"]
            ix0, iy0 = max(x0, fx0), max(y0, fy0)
            ix1, iy1 = min(x1, fx1), min(y1, fy1)
            if ix1 > ix0 and iy1 > iy0:
                face_overlap += ((ix1 - ix0) * (iy1 - iy0)) / z_area
        score = max(0.0, min(100.0, 92.0 - detail * 2.4 - lum_std * 0.25 + uniform_bg_bonus - face_overlap * 180.0))
        return {
            "box": [x0, y0, x1, y1],
            "mean_lum": round(mean_l, 1),
            "detail": round(detail, 2),
            "dark_frac": round(dark_frac, 3),
            "bright_frac": round(bright_frac, 3),
            "face_overlap": round(face_overlap, 3),
            "openness_score": round(score, 1),
        }

    zones = {
        "top_right_impact": _zone_openness(660, 28, 1245, 380),
        "left_monolith": _zone_openness(36, 95, 565, 610),
        "upper_split_left": _zone_openness(24, 14, 650, 148),
        "upper_split_right": _zone_openness(720, 14, 1254, 148),
        "top_left_editorial": _zone_openness(40, 28, 600, 320),
        "bottom_left_editorial": _zone_openness(40, 360, 620, 675),
        "upper_center": _zone_openness(220, 18, 1060, 180),
    }

    # Global dominant vivid palette (top 3 accents)
    palette_hex = [
        quads["left_half"]["hex"],
        quads["right_half"]["hex"],
        _rgb_to_hex(phone_glow_rgb) if phone_glow_detected else quads["top_right"]["hex"],
    ]

    return {
        "width": THUMB_WIDTH,
        "height": THUMB_HEIGHT,
        "detected_faces": detected_faces,
        "quadrants": quads,
        "palette_hex": palette_hex,
        "phone_glow": {
            "detected": phone_glow_detected,
            "rgb": phone_glow_rgb,
            "hex": _rgb_to_hex(phone_glow_rgb),
            "center": phone_glow_center,
        },
        "diagonal_beam": {k: v for k, v in beam.items() if k != "beam_mask"},
        "_beam_mask": beam.get("beam_mask"),
        "zones": zones,
        "overall_mean_lum": round(float(np.mean(lum)), 1),
        "overall_dark_pct": round(float(np.mean(lum < 58.0) * 100.0), 1),
        "overall_bright_pct": round(float(np.mean(lum > 195.0) * 100.0), 1),
    }


# -------------------- 4. Narrative & Art-Direction Planner --------------------

def _score_style_profiles(
    topic: str,
    emotion: str,
    conflict: str,
    overlay_text: str,
    enfoque: str,
    image_analysis: dict[str, Any],
) -> tuple[str, str, dict[str, int]]:
    """Rank the 6 base style profiles and pick a primary + complementary secondary style."""
    blob = _norm_text(f"{topic} {emotion} {conflict} {overlay_text} {enfoque}")
    scores: dict[str, int] = {k: 10 for k in STYLE_PROFILES}
    for sid, spec in STYLE_PROFILES.items():
        for kw in spec["keywords"]:
            if kw in blob:
                scores[sid] += 14

    # Enfoque & scene-structure narrative signals (never auto-triggered by warm background pixels)
    enf = _norm_text(enfoque)
    txt_norm = _norm_text(overlay_text)
    if "conflicto" in enf or "urgencia" in enf:
        scores["URGENCIA_ATENCION"] += 22
    if "roba" in txt_norm or "impulso" in blob:
        scores["URGENCIA_ATENCION"] += 20
    if "contraste" in enf or "|" in overlay_text or "/" in overlay_text or image_analysis.get("diagonal_beam", {}).get("detected"):
        scores["PSICOLOGIA_CONFLICTO_MENTAL"] += 22
        scores["DISCIPLINA_MOTIVACION"] += 22
    if "metafora" in enf or "residuo" in txt_norm or "mental" in txt_norm or "fragment" in blob or "pestana" in blob or "ventana" in blob:
        scores["PSICOLOGIA_CONFLICTO_MENTAL"] += 34
        scores["CIENCIA_CURIOSIDAD"] += 18
    if "terror" in blob or "horror" in blob or "pesadilla" in blob or "espanto" in blob or "maldito" in blob:
        scores["HORROR_MISTERIO"] += 38
    elif "misterio" in blob and not any(w in blob for w in ("borrador", "perfeccion", "habito", "disciplina", "enfoque", "productiv")):
        scores["HORROR_MISTERIO"] += 16
    if "triste" in blob or "nostalg" in blob or "soledad" in blob or "duelo" in blob:
        scores["TRISTEZA_NOSTALGIA"] += 32

    ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
    primary = ranked[0][0]
    secondary = ranked[1][0]
    if primary == "HORROR_MISTERIO" and not any(w in blob for w in ("terror", "horror", "pesadilla", "espanto", "maldito")):
        primary = "PSICOLOGIA_CONFLICTO_MENTAL"
        secondary = "DISCIPLINA_MOTIVACION"
    return primary, secondary, scores


def _normalize_zona_hint(raw: str) -> str:
    z = _norm_text(raw).replace("-", "_").replace(" ", "_")
    mapping = {
        "izquierda": "left_monolith",
        "left": "left_monolith",
        "left_monolith": "left_monolith",
        "arriba_izquierda": "top_left_editorial",
        "superior_izquierda": "top_left_editorial",
        "top_left": "top_left_editorial",
        "top_left_editorial": "top_left_editorial",
        "abajo_izquierda": "bottom_left_editorial",
        "inferior_izquierda": "bottom_left_editorial",
        "bottom_left": "bottom_left_editorial",
        "derecha": "top_right_impact",
        "arriba_derecha": "top_right_impact",
        "superior_derecha": "top_right_impact",
        "top_right": "top_right_impact",
        "top_right_impact": "top_right_impact",
        "abajo_derecha": "top_right_impact",
    }
    return mapping.get(z, z)


def _parse_overlay_hierarchy(text: str, layout_mode: str) -> list[dict[str, Any]]:
    """Decompose overlay text into dominant, complement, and special-treatment tokens automatically."""
    raw = str(text or "").strip().upper()
    if not raw:
        return []

    # 1. Explicit dual contrast split ("CAOS | 12 MINUTOS" or "CAOS / 12 MINUTOS" or "A VS B")
    if "|" in raw or "/" in raw or " VS " in raw:
        parts = [p.strip() for p in re.split(r"\s*(?:\||/|VS)\s*", raw) if p.strip()]
        left_txt = parts[0] if parts else raw
        right_txt = parts[1] if len(parts) > 1 else ""
        segs: list[dict[str, Any]] = [
            {"id": "left_chaos", "text": left_txt, "role": "split_left_chaos", "weight": 1.0}
        ]
        # Check if right side starts with a bold concrete numeral ("12 MINUTOS")
        m_num = re.match(r"^(\d+(?:\s*(?:AM|PM|%))?)\s+(.+)$", right_txt)
        if m_num:
            segs.append({"id": "right_num", "text": m_num.group(1).strip(), "role": "split_right_dominant_num", "weight": 1.15})
            segs.append({"id": "right_unit", "text": m_num.group(2).strip(), "role": "split_right_unit", "weight": 0.62})
        elif right_txt:
            segs.append({"id": "right_calm", "text": right_txt, "role": "split_right_calm", "weight": 0.95})
        return segs

    words = [w for w in raw.split() if w]
    if len(words) == 1:
        return [{"id": "hero", "text": words[0], "role": "dominant", "weight": 1.0}]

    if len(words) == 2:
        # Decide which of the 2 words carries higher visual impact (e.g., RESIDUO over MENTAL, or number over noun)
        w0, w1 = words[0], words[1]
        if re.search(r"\d", w0) and not re.search(r"\d", w1):
            return [
                {"id": "dominant", "text": w0, "role": "dominant", "weight": 1.25},
                {"id": "complement", "text": w1, "role": "complement", "weight": 0.68},
            ]
        # Psychological / metaphorical two-word monolith: both strong, first leads as shattered hero, second anchors in contrasting material
        if layout_mode == "vertical_cinematic_monolith":
            return [
                {"id": "dominant", "text": w0, "role": "dominant_fractured", "weight": 1.12},
                {"id": "secondary_anchor", "text": w1, "role": "special_echo", "weight": 0.86},
            ]
        return [
            {"id": "complement", "text": w0, "role": "complement", "weight": 0.65},
            {"id": "dominant", "text": w1, "role": "dominant", "weight": 1.22},
        ]

    # 3+ words (e.g., "TE ROBA EL FOCO", "NO PODÉS CONCENTRARTE", "10 MINUTOS REALES")
    # Check if first word is a number -> number leads!
    if re.search(r"\d", words[0]):
        return [
            {"id": "dominant", "text": " ".join(words[:2]), "role": "dominant", "weight": 1.18},
            {"id": "complement", "text": " ".join(words[2:]), "role": "complement", "weight": 0.56},
        ]
    # Otherwise final power noun dominates dramatically (e.g., kicker "TE ROBA EL" + colossal hero "FOCO")
    kicker = " ".join(words[:-1])
    hero = words[-1]
    return [
        {"id": "complement", "text": kicker, "role": "complement_kinetic", "weight": 0.48},
        {"id": "dominant", "text": hero, "role": "dominant_impact", "weight": 1.35},
    ]


def plan_cinematic_typography(
    concept: dict[str, Any],
    episode_analysis: dict[str, Any],
    base_image: Image.Image | str,
) -> dict[str, Any]:
    """Full art-direction planner: analyzes episode + image pixels to design a bespoke typography plan."""
    if isinstance(base_image, str):
        with Image.open(base_image) as im_f:
            img_info = analyze_image_for_typography(im_f)
    else:
        img_info = analyze_image_for_typography(base_image)

    topic = str(episode_analysis.get("tema") or episode_analysis.get("titulo_objetivo") or concept.get("concepto") or "")
    emotion = str(concept.get("emocion") or episode_analysis.get("emocion_dominante") or "")
    conflict = str(concept.get("accion") or episode_analysis.get("conflicto_central") or "")
    enfoque = str(concept.get("enfoque") or "")
    # Explicit 0-word / textless support (check key presence so texto_opcional="" never falls back)
    if "texto_opcional" in concept:
        raw_overlay = concept.get("texto_opcional")
    else:
        raw_overlay = concept.get("texto_corto")
    overlay_text = "" if bool(concept.get("sin_texto")) else str(raw_overlay or "").strip().upper()
    zona_hint = _normalize_zona_hint(str(concept.get("zona_texto") or ""))
    arch_hint = str(concept.get("arquitectura_visual") or "").strip().lower()

    # If the Copywriting Director supplied an explicit phrase-driven typography directive, adopt its
    # materials, hierarchy, colours, 3D effects, lighting & particle motif directly (adapting spatial zone to image pixels)!
    copy_dir = concept.get("copy_typography_directive")
    if isinstance(copy_dir, dict) and copy_dir.get("segments"):
        zones = img_info["zones"]
        dir_layout = str(copy_dir.get("layout_mode") or "")
        if dir_layout == "dual_world_contrast" or "|" in overlay_text:
            layout_mode = "dual_world_contrast"
            placement_zone = "dual_split_crown"
        elif dir_layout == "vertical_cinematic_monolith" or zona_hint in ("top_left", "left_monolith"):
            layout_mode = "vertical_cinematic_monolith"
            placement_zone = "left_monolith"
        elif zona_hint == "top_right" or zones["top_right_impact"]["openness_score"] >= zones["left_monolith"]["openness_score"]:
            layout_mode = "kinetic_anchor_stack"
            placement_zone = "top_right_impact"
        else:
            layout_mode = "vertical_cinematic_monolith"
            placement_zone = "left_monolith"

        adopted_segs: list[dict[str, Any]] = []
        for sg in copy_dir["segments"]:
            s_copy = dict(sg)
            # Ensure tuple types for Pillow/NumPy shading
            for tk in ("extrusion_near", "extrusion_far", "rim_glow_rgb", "bounce_rgb", "stroke_rgb"):
                if tk in s_copy and isinstance(s_copy[tk], list):
                    s_copy[tk] = tuple(int(c) for c in s_copy[tk])
            if "extrusion_vec" in s_copy and isinstance(s_copy["extrusion_vec"], list):
                s_copy["extrusion_vec"] = tuple(float(c) for c in s_copy["extrusion_vec"])
            if "gradient_stops" in s_copy and isinstance(s_copy["gradient_stops"], list):
                s_copy["gradient_stops"] = [tuple(int(c) for c in st) for st in s_copy["gradient_stops"]]
            adopted_segs.append(s_copy)

        return {
            "engine_version": ENGINE_VERSION,
            "variant_id": str(concept.get("id") or ""),
            "overlay_text": overlay_text or str(copy_dir.get("phrase") or ""),
            "primary_style": str(copy_dir.get("primary_style") or "PSICOLOGIA_CONFLICTO_MENTAL"),
            "secondary_style": str(copy_dir.get("secondary_style") or "DISCIPLINA_MOTIVACION"),
            "hybrid_style_label": str(copy_dir.get("hybrid_style_label") or copy_dir.get("primary_style") or ""),
            "layout_mode": layout_mode,
            "placement_zone": placement_zone,
            "particle_motif": str(copy_dir.get("particle_motif") or "bokeh_motes"),
            "segments": adopted_segs,
            "narrative_justifications": list(copy_dir.get("narrative_justifications") or copy_dir.get("meaning_reinforcement") or []),
            "driven_by_copy_director": True,
            "editorial_promise": copy_dir.get("editorial_promise"),
            "dominant_word": str(copy_dir.get("dominant_word") or ""),
            "secondary_words": list(copy_dir.get("secondary_words") or []),
            "image_analysis": {k: v for k, v in img_info.items() if not k.startswith("_")},
            "mobile_legibility_budget": {
                "word_count": len([w for w in re.split(r"[\s|/]+", overlay_text) if w]),
                "min_dominant_height_px": 108,
                "clock_br_reserved": [1060, 595, 1280, 720],
                "face_clearance_enforced": True,
            },
        }

    primary_id, secondary_id, style_scores = _score_style_profiles(
        topic=topic,
        emotion=emotion,
        conflict=conflict,
        overlay_text=overlay_text,
        enfoque=enfoque,
        image_analysis=img_info,
    )
    explicit_style = str(
        concept.get("style_profile")
        or concept.get("estilo")
        or concept.get("estilo_tipografico")
        or ""
    ).strip().upper()
    if explicit_style in ("EDITORIAL_LIMPIO", "EDITORIAL_PLANO", "FLAT_EDITORIAL"):
        primary_id = "DISCIPLINA_MOTIVACION"
        secondary_id = "CIENCIA_CURIOSIDAD"
    elif explicit_style in STYLE_PROFILES:
        primary_id = explicit_style
    primary = STYLE_PROFILES[primary_id]
    secondary = STYLE_PROFILES[secondary_id]

    # Choose composition architecture driven by ACTUAL explicit zone first, then image structure
    has_split_text = ("|" in overlay_text) or ("/" in overlay_text) or (" VS " in overlay_text)
    has_beam = bool(img_info["diagonal_beam"].get("detected"))
    has_phone = bool(img_info["phone_glow"].get("detected"))
    zones = img_info["zones"]

    if has_split_text or (has_beam and "contraste" in _norm_text(enfoque)) or arch_hint == "diagonal_split_duel":
        layout_mode = "dual_world_contrast"
        hybrid_label = "PSICOLOGIA_CONFLICTO_MENTAL + DISCIPLINA_MOTIVACION"
        placement_zone = "dual_split_crown"
        dominant_style = "PSICOLOGIA_CONFLICTO_MENTAL"
        secondary_style = "DISCIPLINA_MOTIVACION"
    elif zona_hint in ("left_monolith", "bottom_left_editorial"):
        layout_mode = "vertical_cinematic_monolith"
        hybrid_label = f"{primary_id} + CIENCIA_CURIOSIDAD" if primary_id != "CIENCIA_CURIOSIDAD" else "CIENCIA_CURIOSIDAD + PSICOLOGIA_CONFLICTO_MENTAL"
        placement_zone = zona_hint
        dominant_style = primary_id
        secondary_style = "CIENCIA_CURIOSIDAD"
    elif zona_hint == "top_left_editorial":
        layout_mode = "kinetic_anchor_stack"
        hybrid_label = f"{primary_id} + {secondary_id}"
        placement_zone = "top_left_editorial"
        dominant_style = primary_id
        secondary_style = secondary_id
    elif zona_hint == "top_right_impact":
        layout_mode = "kinetic_anchor_stack"
        hybrid_label = f"{primary_id} + {secondary_id}"
        placement_zone = "top_right_impact"
        dominant_style = primary_id
        secondary_style = secondary_id
    elif (
        zones["left_monolith"]["openness_score"] >= max(zones["top_right_impact"]["openness_score"], 62.0)
        and (not zona_hint or "metafora" in _norm_text(enfoque) or "residuo" in _norm_text(overlay_text))
    ):
        layout_mode = "vertical_cinematic_monolith"
        hybrid_label = f"{primary_id} + CIENCIA_CURIOSIDAD" if primary_id != "CIENCIA_CURIOSIDAD" else "CIENCIA_CURIOSIDAD + PSICOLOGIA_CONFLICTO_MENTAL"
        placement_zone = "left_monolith"
        dominant_style = primary_id
        secondary_style = "CIENCIA_CURIOSIDAD"
    elif has_phone or zones["top_right_impact"]["openness_score"] >= 68.0:
        layout_mode = "kinetic_anchor_stack"
        hybrid_label = f"{primary_id} + {secondary_id}"
        placement_zone = "top_right_impact"
        dominant_style = primary_id
        secondary_style = secondary_id
    else:
        best_z = max(("top_right_impact", "left_monolith", "top_left_editorial"), key=lambda k: zones[k]["openness_score"])
        placement_zone = best_z
        layout_mode = "vertical_cinematic_monolith" if best_z == "left_monolith" else "kinetic_anchor_stack"
        hybrid_label = f"{primary_id} + {secondary_id}"
        dominant_style = primary_id
        secondary_style = secondary_id

    segments = _parse_overlay_hierarchy(overlay_text, layout_mode)
    topic_norm = _norm_text(f"{topic} {conflict} {overlay_text}")
    episode_mentions_phone = any(k in topic_norm for k in ("celular", "smartphone", "pantalla", "notificacion", "telefono"))
    phone_fx_justified = bool(has_phone and episode_mentions_phone)

    # Assign tailored per-segment material, font, gradient, lighting & physical treatments!
    phone_rgb = tuple(img_info["phone_glow"]["rgb"])
    styled_segments: list[dict[str, Any]] = []
    narrative_justifications: list[str] = []

    if not overlay_text:
        return {
            "engine_version": ENGINE_VERSION,
            "variant_id": str(concept.get("id") or ""),
            "overlay_text": "",
            "textless": True,
            "primary_style": "SIN_TEXTO",
            "secondary_style": "",
            "hybrid_style_label": "SIN_TEXTO (imagen pura)",
            "layout_mode": "textless",
            "placement_zone": "none",
            "particle_motif": "none",
            "segments": [],
            "narrative_justifications": [
                "Miniatura sin texto superpuesto: el rostro, el gesto o la metáfora visual cargan el 100 % de la tensión junto con el título."
            ],
            "style_scores": style_scores,
            "image_analysis": {k: v for k, v in img_info.items() if not k.startswith("_")},
            "mobile_legibility_budget": {
                "word_count": 0,
                "min_dominant_height_px": 0,
                "clock_br_reserved": [1060, 595, 1280, 720],
                "face_clearance_enforced": True,
            },
        }

    if layout_mode == "kinetic_anchor_stack":
        bounce_col = phone_rgb if phone_fx_justified else primary["bounce_rgb"]
        secondary_glow = (0, 232, 255) if phone_fx_justified else primary["rim_glow_rgb"]

        narrative_justifications = [
            f"Composición jerárquica en {placement_zone} con estilo {dominant_style} adaptado a la paleta y al conflicto real del episodio.",
            "Contraste tipográfico entre disparador superior y palabra núcleo para lectura instantánea (<1 s) a escala móvil.",
            "Zona de colocación verificada contra mapas de rostros y reserva del indicador de duración de YouTube.",
        ]
        for seg in segments:
            if seg["role"] in ("dominant_impact", "dominant"):
                styled_segments.append({
                    **seg,
                    "style_profile": dominant_style,
                    "font_family": "heavy_italic" if dominant_style == "URGENCIA_ATENCION" else STYLE_PROFILES[dominant_style]["font_dominant"],
                    "material": "molten_gold_chrome" if dominant_style == "URGENCIA_ATENCION" else STYLE_PROFILES[dominant_style]["material"],
                    "gradient_stops": [(255, 254, 240), (255, 212, 22), (214, 92, 6)] if dominant_style == "URGENCIA_ATENCION" else STYLE_PROFILES[dominant_style]["gradient_stops"],
                    "extrusion_near": (124, 34, 96) if phone_fx_justified else STYLE_PROFILES[dominant_style]["extrusion_rgb_near"],
                    "extrusion_far": (18, 6, 38) if phone_fx_justified else STYLE_PROFILES[dominant_style]["extrusion_rgb_far"],
                    "extrusion_depth": 22 if dominant_style == "URGENCIA_ATENCION" else STYLE_PROFILES[dominant_style]["extrusion_depth"],
                    "extrusion_vec": (-0.34, 0.94),
                    "bevel_strength": 4.4 if dominant_style == "URGENCIA_ATENCION" else STYLE_PROFILES[dominant_style]["bevel_strength"],
                    "shininess": 64.0 if dominant_style == "URGENCIA_ATENCION" else STYLE_PROFILES[dominant_style]["shininess"],
                    "rim_glow_rgb": secondary_glow,
                    "bounce_rgb": bounce_col,
                    "bounce_from": "bottom",
                    "tilt_deg": -5.5 if dominant_style == "URGENCIA_ATENCION" else STYLE_PROFILES[dominant_style]["tilt_deg"],
                    "perspective_skew": 0.08 if dominant_style == "URGENCIA_ATENCION" else STYLE_PROFILES[dominant_style]["perspective_skew"],
                    "stroke_rgb": (14, 8, 28),
                    "stroke_width": 6,
                    "effects": list(STYLE_PROFILES[dominant_style]["treatments"]),
                })
            else:
                styled_segments.append({
                    **seg,
                    "style_profile": secondary_style,
                    "font_family": "heavy_italic" if dominant_style == "URGENCIA_ATENCION" else STYLE_PROFILES[secondary_style]["font_complement"],
                    "material": "brushed_titanium",
                    "gradient_stops": [(255, 255, 255), (218, 206, 255), (146, 128, 224)] if phone_fx_justified else [(255, 255, 255), (215, 225, 240), (145, 160, 185)],
                    "extrusion_near": (64, 30, 118) if phone_fx_justified else (45, 52, 72),
                    "extrusion_far": (14, 8, 34),
                    "extrusion_depth": 11,
                    "extrusion_vec": (-0.34, 0.94),
                    "bevel_strength": 2.8,
                    "shininess": 44.0,
                    "rim_glow_rgb": bounce_col,
                    "bounce_rgb": secondary_glow,
                    "bounce_from": "bottom",
                    "tilt_deg": -5.5 if dominant_style == "URGENCIA_ATENCION" else 0.0,
                    "perspective_skew": 0.05 if dominant_style == "URGENCIA_ATENCION" else 0.0,
                    "stroke_rgb": (12, 8, 26),
                    "stroke_width": 5,
                    "effects": ["extrusion_3d", "bevel_relief", "multilayer_shadow"],
                })
        particle_motif = "electric_siphon" if phone_fx_justified else "none"

    elif layout_mode == "dual_world_contrast":
        narrative_justifications = [
            f"Oposición formal en dos polos ({overlay_text}) separando tensión izquierda y resolución/contraste derecho.",
            "Jerarquía clara entre ambos términos para lectura comparativa inmediata en móvil.",
            "Ubicación superior despejada protegiendo rostros, ojos y esquina inferior derecha del reloj.",
        ]
        for seg in segments:
            if seg["role"] == "split_left_chaos":
                styled_segments.append({
                    **seg,
                    "style_profile": "PSICOLOGIA_CONFLICTO_MENTAL",
                    "font_family": "heavy_block",
                    "material": "cracked_obsidian",
                    "gradient_stops": [(255, 232, 168), (255, 92, 58), (168, 24, 142)],
                    "extrusion_near": (88, 14, 72),
                    "extrusion_far": (22, 4, 30),
                    "extrusion_depth": 16,
                    "extrusion_vec": (-0.42, 0.90),
                    "bevel_strength": 3.4,
                    "shininess": 38.0,
                    "rim_glow_rgb": (255, 118, 42),
                    "bounce_rgb": (176, 62, 235),
                    "bounce_from": "bottom",
                    "tilt_deg": 3.2,
                    "per_letter_jitter": True,
                    "perspective_skew": 0.04,
                    "stroke_rgb": (18, 4, 26),
                    "stroke_width": 6,
                    "effects": ["extrusion_3d", "bevel_relief", "per_letter_jitter", "cracks", "rgb_split", "slice_glitch", "multilayer_shadow"],
                })
            elif seg["role"] == "split_right_dominant_num":
                styled_segments.append({
                    **seg,
                    "style_profile": "DISCIPLINA_MOTIVACION",
                    "font_family": "heavy_block",
                    "material": "brushed_titanium",
                    "gradient_stops": [(255, 255, 255), (178, 255, 244), (0, 212, 192)],
                    "extrusion_near": (12, 92, 98),
                    "extrusion_far": (4, 24, 32),
                    "extrusion_depth": 15,
                    "extrusion_vec": (0.28, 0.94),
                    "bevel_strength": 3.8,
                    "shininess": 68.0,
                    "rim_glow_rgb": (0, 245, 212),
                    "bounce_rgb": (140, 255, 240),
                    "bounce_from": "left",
                    "tilt_deg": 0.0,
                    "perspective_skew": 0.0,
                    "stroke_rgb": (6, 22, 28),
                    "stroke_width": 5,
                    "effects": ["extrusion_3d", "bevel_relief", "brushed_metal_texture", "specular_sweep", "multilayer_shadow"],
                })
            else:
                styled_segments.append({
                    **seg,
                    "style_profile": "CIENCIA_CURIOSIDAD",
                    "font_family": "heavy_block",
                    "material": "frosted_holo_glass",
                    "gradient_stops": [(248, 255, 254), (154, 255, 240), (14, 194, 184)],
                    "extrusion_near": (14, 78, 86),
                    "extrusion_far": (4, 20, 28),
                    "extrusion_depth": 11,
                    "extrusion_vec": (0.22, 0.95),
                    "bevel_strength": 3.2,
                    "shininess": 64.0,
                    "rim_glow_rgb": (0, 245, 212),
                    "bounce_rgb": (0, 245, 212),
                    "bounce_from": "left",
                    "tilt_deg": 0.0,
                    "perspective_skew": 0.0,
                    "stroke_rgb": (6, 20, 26),
                    "stroke_width": 4,
                    "effects": ["extrusion_3d", "bevel_relief", "frosted_glass", "specular_sweep", "multilayer_shadow"],
                })
        particle_motif = "chaos_embers_vs_calm_glints"

    else:
        narrative_justifications = [
            f"Composición monolítica asimétrica en {placement_zone} con estilo {dominant_style} sobre espacio negativo real.",
            "Jerarquía tipográfica de lectura inmediata en móvil respetando rostros, ojos y zona del indicador de duración.",
        ]
        for idx, seg in enumerate(segments):
            if idx == 0 or seg["role"] in ("dominant_fractured", "dominant"):
                styled_segments.append({
                    **seg,
                    "style_profile": dominant_style,
                    "font_family": STYLE_PROFILES[dominant_style]["font_dominant"],
                    "material": "shattered_glass" if dominant_style == "PSICOLOGIA_CONFLICTO_MENTAL" else STYLE_PROFILES[dominant_style]["material"],
                    "gradient_stops": [(245, 254, 255), (132, 232, 252), (32, 128, 166)] if dominant_style in ("PSICOLOGIA_CONFLICTO_MENTAL", "CIENCIA_CURIOSIDAD") else STYLE_PROFILES[dominant_style]["gradient_stops"],
                    "extrusion_near": (24, 78, 108) if dominant_style in ("PSICOLOGIA_CONFLICTO_MENTAL", "CIENCIA_CURIOSIDAD") else STYLE_PROFILES[dominant_style]["extrusion_rgb_near"],
                    "extrusion_far": (6, 18, 30),
                    "extrusion_depth": 17,
                    "extrusion_vec": (0.42, 0.88),
                    "bevel_strength": 3.6,
                    "shininess": 58.0,
                    "rim_glow_rgb": (64, 232, 255) if dominant_style in ("PSICOLOGIA_CONFLICTO_MENTAL", "CIENCIA_CURIOSIDAD") else STYLE_PROFILES[dominant_style]["rim_glow_rgb"],
                    "bounce_rgb": (255, 190, 62),
                    "bounce_from": "right",
                    "tilt_deg": -1.6 if dominant_style == "PSICOLOGIA_CONFLICTO_MENTAL" else STYLE_PROFILES[dominant_style]["tilt_deg"],
                    "perspective_skew": 0.05,
                    "stroke_rgb": (6, 18, 30),
                    "stroke_width": 6,
                    "effects": list(STYLE_PROFILES[dominant_style]["treatments"]),
                })
            else:
                styled_segments.append({
                    **seg,
                    "style_profile": secondary_style,
                    "font_family": "heavy_block",
                    "material": "molten_gold_chrome" if dominant_style != "TRISTEZA_NOSTALGIA" else "weathered_stone",
                    "gradient_stops": [(255, 246, 206), (255, 204, 34), (206, 112, 12)] if dominant_style != "TRISTEZA_NOSTALGIA" else [(238, 228, 214), (186, 170, 152), (104, 96, 90)],
                    "extrusion_near": (108, 56, 12) if dominant_style != "TRISTEZA_NOSTALGIA" else (52, 48, 46),
                    "extrusion_far": (24, 14, 6),
                    "extrusion_depth": 15,
                    "extrusion_vec": (0.36, 0.90),
                    "bevel_strength": 3.2,
                    "shininess": 46.0,
                    "rim_glow_rgb": (255, 198, 48),
                    "bounce_rgb": (48, 214, 245),
                    "bounce_from": "top",
                    "tilt_deg": -1.0,
                    "perspective_skew": 0.03,
                    "stroke_rgb": (16, 12, 8),
                    "stroke_width": 5,
                    "effects": ["extrusion_3d", "bevel_relief", "ghost_echo", "specular_sweep", "multilayer_shadow"],
                })
        particle_motif = "none" if dominant_style not in ("HORROR_MISTERIO",) else STYLE_PROFILES[dominant_style]["particle_motif"]

    return {
        "engine_version": ENGINE_VERSION,
        "variant_id": str(concept.get("id") or ""),
        "overlay_text": overlay_text,
        "primary_style": dominant_style,
        "secondary_style": secondary_style,
        "hybrid_style_label": hybrid_label,
        "layout_mode": layout_mode,
        "placement_zone": placement_zone,
        "particle_motif": particle_motif,
        "segments": styled_segments,
        "narrative_justifications": narrative_justifications,
        "style_scores": style_scores,
        "image_analysis": {k: v for k, v in img_info.items() if not k.startswith("_")},
        "mobile_legibility_budget": {
            "word_count": len([w for w in re.split(r"[\s|/]+", overlay_text) if w]),
            "min_dominant_height_px": 108,
            "clock_br_reserved": [1060, 595, 1280, 720],
            "face_clearance_enforced": True,
        },
    }


# -------------------- 5. Procedural Material Shaders & 3D Glyph Primitives --------------------

def _make_multi_stop_gradient(h: int, w: int, stops: list[tuple[int, int, int]], direction: str = "vertical") -> np.ndarray:
    """Create a smooth float32 (H, W, 3) RGB gradient from 2+ color stops."""
    if len(stops) < 2:
        c = stops[0] if stops else (255, 255, 255)
        return np.full((h, w, 3), c, dtype=np.float32)

    if direction == "diagonal":
        yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
        xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
        t = np.clip(0.72 * yy + 0.28 * xx, 0.0, 1.0)
    elif direction == "horizontal":
        t = np.broadcast_to(np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :], (h, w))
    else:
        t = np.broadcast_to(np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None], (h, w))

    n = len(stops) - 1
    scaled = t * n
    idx = np.clip(np.floor(scaled).astype(np.int32), 0, n - 1)
    frac = (scaled - idx)[:, :, None]
    arr_stops = np.asarray(stops, dtype=np.float32)
    c0 = arr_stops[idx]
    c1 = arr_stops[idx + 1]
    return c0 * (1.0 - frac) + c1 * frac


def _generate_material_modulation(h: int, w: int, material: str, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Return (albedo_mul [H,W,3], additive_specular [H,W,3]) procedural material shaders."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    yn = yy / max(1.0, float(h))
    xn = xx / max(1.0, float(w))

    mul = np.ones((h, w, 3), dtype=np.float32)
    spec = np.zeros((h, w, 3), dtype=np.float32)

    if material == "molten_gold_chrome":
        # Sculpted metallic gold-chrome satin sheen + bold diagonal chrome horizon band
        horiz = 0.88 + 0.22 * np.sin(yn * 18.0 + 0.5) * np.exp(-((yn - 0.42) ** 2) * 5.0)
        fine = rng.normal(1.0, 0.032, size=(h, 1)).astype(np.float32)
        mul *= (horiz * fine)[:, :, None]
        # Crisp glossy chrome reflection sweep across upper-middle face + dark metallic crease below it
        band = np.exp(-(((yn - 0.24 + 0.16 * (xn - 0.5)) / 0.09) ** 2))
        crease = np.exp(-(((yn - 0.44 + 0.16 * (xn - 0.5)) / 0.07) ** 2))
        band2 = np.exp(-(((yn - 0.68 + 0.14 * (xn - 0.5)) / 0.06) ** 2)) * 0.52
        mul *= (1.0 - crease * 0.24)[:, :, None]
        spec[:, :, 0] += (band * 96.0 + band2 * 52.0)
        spec[:, :, 1] += (band * 92.0 + band2 * 44.0)
        spec[:, :, 2] += (band * 68.0 + band2 * 24.0)

    elif material == "brushed_titanium":
        # Fine anisotropic horizontal brushed-steel striations + razor specular sweep
        streak_rows = rng.normal(1.0, 0.065, size=(h, 1)).astype(np.float32)
        streak_cols = rng.normal(1.0, 0.025, size=(1, w)).astype(np.float32)
        grain = np.clip(streak_rows * 0.78 + streak_cols * 0.22, 0.82, 1.18)
        mul *= grain[:, :, None]
        # Diagonal machined metal sheen
        sheen = np.exp(-(((xn * 0.55 + yn * 0.85 - 0.56) / 0.12) ** 2))
        sheen2 = np.exp(-(((xn * 0.55 + yn * 0.85 - 0.92) / 0.07) ** 2)) * 0.5
        s = sheen * 88.0 + sheen2 * 52.0
        spec[:, :, 0] += s * 0.85
        spec[:, :, 1] += s * 1.0
        spec[:, :, 2] += s * 1.0

    elif material in ("frosted_holo_glass", "shattered_glass"):
        # Frosted crystalline interior + sharp diagonal glass specular streaks + faint scanlines
        frost = rng.normal(1.0, 0.045, size=(h, w)).astype(np.float32)
        frost_im = Image.fromarray(np.clip(frost * 128.0, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
        frost_sm = np.asarray(frost_im, dtype=np.float32) / 128.0
        scan = 0.96 + 0.04 * np.sin(yy * 0.95)
        mul *= (frost_sm * scan)[:, :, None]
        # Two crisp glass specular reflection bands cutting diagonally
        diag1 = np.exp(-(((xn * 0.72 - yn * 0.58 - 0.02) / 0.085) ** 2))
        diag2 = np.exp(-(((xn * 0.72 - yn * 0.58 - 0.34) / 0.045) ** 2)) * 0.65
        g = diag1 * 105.0 + diag2 * 78.0
        spec[:, :, 0] += g * 0.85
        spec[:, :, 1] += g * 0.98
        spec[:, :, 2] += g * 1.05
        # Subtle prismatic rainbow edge shimmer on shattered glass
        if material == "shattered_glass":
            prism = np.sin((xn * 9.0 + yn * 5.0) * math.pi)
            spec[:, :, 0] += np.maximum(0.0, prism) * 16.0
            spec[:, :, 2] += np.maximum(0.0, -prism) * 22.0

    elif material == "cracked_obsidian":
        # Charred irregular texture with glowing magma/ember micro-veins
        coarse = rng.normal(0.96, 0.10, size=(max(4, h // 6), max(4, w // 6))).astype(np.float32)
        c_im = Image.fromarray(np.clip(coarse * 128.0, 0, 255).astype(np.uint8)).resize((w, h), Image.Resampling.BILINEAR)
        c_arr = np.asarray(c_im, dtype=np.float32) / 128.0
        mul *= np.clip(c_arr, 0.74, 1.18)[:, :, None]
        # Fiery inner heat glow rising from bottom
        heat = np.exp(-(((yn - 0.78) / 0.28) ** 2))
        spec[:, :, 0] += heat * 56.0
        spec[:, :, 1] += heat * 26.0
        spec[:, :, 2] += heat * 12.0

    elif material == "weathered_stone":
        # Tactile matte stone / cinema patina grain
        coarse = rng.normal(0.98, 0.08, size=(max(4, h // 4), max(4, w // 4))).astype(np.float32)
        c_im = Image.fromarray(np.clip(coarse * 128.0, 0, 255).astype(np.uint8)).resize((w, h), Image.Resampling.BILINEAR)
        c_arr = np.asarray(c_im, dtype=np.float32) / 128.0
        mul *= np.clip(c_arr, 0.80, 1.14)[:, :, None]
        soft_top = np.exp(-(((yn - 0.18) / 0.25) ** 2))
        spec[:, :, 0] += soft_top * 34.0
        spec[:, :, 1] += soft_top * 30.0
        spec[:, :, 2] += soft_top * 24.0

    elif material == "minted_bullion_gold":
        # Stamped 24k bullion gold: satin metallic grain + engraved rim sheen (NO purple neon!)
        fine = rng.normal(1.0, 0.045, size=(h, 1)).astype(np.float32)
        micro = rng.normal(1.0, 0.025, size=(max(4, h // 3), max(4, w // 3))).astype(np.float32)
        m_im = Image.fromarray(np.clip(micro * 128.0, 0, 255).astype(np.uint8)).resize((w, h), Image.Resampling.BILINEAR)
        mul *= np.clip((fine * (np.asarray(m_im, dtype=np.float32) / 128.0)), 0.84, 1.16)[:, :, None]
        # Crisp warm coinage specular band
        coin_band = np.exp(-(((xn * 0.45 + yn * 0.88 - 0.42) / 0.10) ** 2))
        coin_band2 = np.exp(-(((xn * 0.45 + yn * 0.88 - 0.78) / 0.06) ** 2)) * 0.55
        s = coin_band * 102.0 + coin_band2 * 64.0
        spec[:, :, 0] += s * 1.05
        spec[:, :, 1] += s * 0.90
        spec[:, :, 2] += s * 0.42

    elif material == "matte_editorial_ink":
        # High-contrast tactile poster/cotton-paper print — clean, modern, subtle tooth (NOT chrome!)
        paper = rng.normal(0.99, 0.055, size=(max(4, h // 2), max(4, w // 2))).astype(np.float32)
        p_im = Image.fromarray(np.clip(paper * 128.0, 0, 255).astype(np.uint8)).resize((w, h), Image.Resampling.BILINEAR)
        mul *= np.clip(np.asarray(p_im, dtype=np.float32) / 128.0, 0.86, 1.12)[:, :, None]
        # Subtle matte top directional falloff so editorial print still feels lit in 3D space
        top_falloff = np.exp(-(((yn - 0.14) / 0.34) ** 2))
        spec[:, :, 0] += top_falloff * 28.0
        spec[:, :, 1] += top_falloff * 28.0
        spec[:, :, 2] += top_falloff * 26.0

    elif material == "red_ink_correction":
        # Surgical crimson editorial stamp / red-pen density variation
        ink = rng.normal(0.96, 0.085, size=(max(4, h // 3), max(4, w // 3))).astype(np.float32)
        i_im = Image.fromarray(np.clip(ink * 128.0, 0, 255).astype(np.uint8)).resize((w, h), Image.Resampling.BILINEAR)
        mul *= np.clip(np.asarray(i_im, dtype=np.float32) / 128.0, 0.78, 1.18)[:, :, None]
        edge_sheen = np.exp(-(((yn - 0.22) / 0.20) ** 2))
        spec[:, :, 0] += edge_sheen * 54.0
        spec[:, :, 1] += edge_sheen * 18.0
        spec[:, :, 2] += edge_sheen * 20.0

    elif material == "haunted_cracked_bone":
        # Decayed horror bone/stone patina with dark organic blotches & unsettling crimson-soot lower stain
        blotch = rng.normal(0.92, 0.14, size=(max(4, h // 7), max(4, w // 7))).astype(np.float32)
        b_im = Image.fromarray(np.clip(blotch * 128.0, 0, 255).astype(np.uint8)).resize((w, h), Image.Resampling.BILINEAR)
        b_arr = np.asarray(b_im, dtype=np.float32) / 128.0
        grit = rng.normal(1.0, 0.06, size=(h, w)).astype(np.float32)
        mul *= np.clip(b_arr * grit, 0.62, 1.16)[:, :, None]
        # Cold lunar graze on upper crest + dark eerie lower decay
        lunar = np.exp(-(((yn - 0.12) / 0.16) ** 2))
        spec[:, :, 0] += lunar * 36.0
        spec[:, :, 1] += lunar * 40.0
        spec[:, :, 2] += lunar * 38.0

    elif material == "midnight_alarm_led":
        # Crisp glowing digital clock phosphor segments with horizontal LED scan lines
        scan = 0.90 + 0.10 * np.sin(yy * 1.45)
        mul *= scan[:, :, None]
        core = np.exp(-(((yn - 0.45) / 0.32) ** 2))
        spec[:, :, 0] += core * 76.0
        spec[:, :, 1] += core * 34.0
        spec[:, :, 2] += core * 24.0

    elif material == "forged_monolith_iron":
        # Heavy brutalist cast-iron / hammered architectural steel with steep directional spotlight
        hammer = rng.normal(0.96, 0.09, size=(max(4, h // 5), max(4, w // 5))).astype(np.float32)
        h_im = Image.fromarray(np.clip(hammer * 128.0, 0, 255).astype(np.uint8)).resize((w, h), Image.Resampling.BILINEAR)
        h_arr = np.asarray(h_im, dtype=np.float32) / 128.0
        brush = rng.normal(1.0, 0.04, size=(h, 1)).astype(np.float32)
        mul *= np.clip(h_arr * brush, 0.72, 1.18)[:, :, None]
        beam = np.exp(-(((xn * 0.62 + yn * 0.78 - 0.48) / 0.14) ** 2))
        spec[:, :, 0] += beam * 82.0
        spec[:, :, 1] += beam * 84.0
        spec[:, :, 2] += beam * 88.0

    elif material == "blueprint_technical_glass":
        # Clean scientific optical glass with subtle calibrated grid micro-lines
        grid_y = (np.sin(yy * 0.55) > 0.96).astype(np.float32) * 0.10
        grid_x = (np.sin(xx * 0.55) > 0.96).astype(np.float32) * 0.08
        mul *= (1.0 - (grid_y + grid_x) * 0.45)[:, :, None]
        opt = np.exp(-(((xn * 0.65 - yn * 0.55 - 0.08) / 0.10) ** 2))
        spec[:, :, 0] += opt * 64.0
        spec[:, :, 1] += opt * 96.0
        spec[:, :, 2] += opt * 108.0

    return mul, spec


def _draw_cracks_onto_rgba(
    face_rgba: Image.Image,
    alpha_mask: np.ndarray,
    crack_rgb: tuple[int, int, int],
    glow_rgb: tuple[int, int, int],
    seed: int,
    count: int = 5,
) -> Image.Image:
    """Draw sharp jagged fracture cracks (dark fissure + glowing hairline edge) strictly inside glyph pixels."""
    w, h = face_rgba.size
    ys, xs = np.where(alpha_mask > 0.45)
    if len(xs) < 400:
        return face_rgba
    x0, x1 = int(xs.min()), int(xs.max())
    y0, y1 = int(ys.min()), int(ys.max())
    rng = np.random.default_rng(seed + 77)

    crack_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cd = ImageDraw.Draw(crack_layer)
    glow_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_layer)

    span_x = max(20, x1 - x0)
    span_y = max(20, y1 - y0)
    for idx in range(count):
        sx = int(x0 + (idx + 0.35 + rng.uniform(-0.18, 0.18)) * (span_x / max(1, count)))
        sy = int(y0 + rng.uniform(0.0, 0.22) * span_y)
        pts = [(sx, sy)]
        cur_x, cur_y = float(sx), float(sy)
        steps = int(rng.integers(5, 9))
        dy_step = (span_y * rng.uniform(0.55, 0.95)) / steps
        dx_bias = rng.uniform(-0.38, 0.38) * dy_step
        for _ in range(steps):
            cur_x += dx_bias + rng.uniform(-16.0, 16.0)
            cur_y += dy_step * rng.uniform(0.75, 1.25)
            pts.append((int(cur_x), int(cur_y)))
        # Subtle bright fracture edge + razor dark core fissure
        gd.line(pts, fill=(*glow_rgb, 165), width=5)
        cd.line(pts, fill=(*crack_rgb, 210), width=2)
        # Small branch fracture
        if len(pts) >= 4:
            bx, by = pts[len(pts) // 2]
            b_pts = [(bx, by), (bx + int(rng.integers(-24, 25)), by + int(rng.integers(10, 30)))]
            gd.line(b_pts, fill=(*glow_rgb, 125), width=3)
            cd.line(b_pts, fill=(*crack_rgb, 185), width=2)

    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(2.0))
    combined = Image.alpha_composite(glow_layer, crack_layer)
    # Clip cracks strictly to glyph alpha so they never bleed outside letter silhouettes
    c_arr = np.asarray(combined, dtype=np.float32)
    c_arr[:, :, 3] *= np.clip(alpha_mask, 0.0, 1.0)
    clipped = Image.fromarray(np.clip(c_arr, 0, 255).astype(np.uint8), mode="RGBA")
    return Image.alpha_composite(face_rgba, clipped)


def _apply_melt_drips(mask_l: Image.Image, seed: int) -> Image.Image:
    """Pull glossy tapered downward drips from the bottom edge of letters (for HORROR_MISTERIO)."""
    arr = np.asarray(mask_l, dtype=np.uint8)
    h, w = arr.shape
    ys, xs = np.where(arr > 140)
    if len(xs) < 200:
        return mask_l
    x0, x1 = int(xs.min()), int(xs.max())
    rng = np.random.default_rng(seed + 313)
    out = mask_l.copy()
    dr = ImageDraw.Draw(out)
    n_drips = max(5, min(14, (x1 - x0) // 65))
    for i in range(n_drips):
        dx = int(x0 + (i + 0.5 + rng.uniform(-0.3, 0.3)) * ((x1 - x0) / n_drips))
        dx = max(4, min(w - 5, dx))
        col_ys = np.where(arr[:, dx] > 140)[0]
        if len(col_ys) == 0:
            continue
        by = int(col_ys.max())
        length = int(rng.integers(20, 62))
        rad = int(rng.integers(4, 9))
        end_y = min(h - rad - 4, by + length)
        if end_y <= by + 6:
            continue
        dr.polygon([(dx - rad, by - 4), (dx + rad, by - 4), (dx + max(2, rad // 2), end_y), (dx - max(2, rad // 2), end_y)], fill=255)
        dr.ellipse([dx - rad, end_y - rad, dx + rad, end_y + rad], fill=255)
    return out.filter(ImageFilter.GaussianBlur(1.2))


def _apply_controlled_slice_glitch(
    rgba_im: Image.Image,
    seed: int,
    n_slices: int = 4,
    max_shift_px: int = 12,
    rgb_split_px: int = 4,
) -> Image.Image:
    """Apply subtle horizontal optical slices + crisp RGB chromatic edge split while preserving mobile legibility."""
    arr = np.asarray(rgba_im, dtype=np.uint8).copy()
    h, w, _ = arr.shape
    ys = np.where(arr[:, :, 3] > 80)[0]
    if len(ys) < 100:
        return rgba_im
    y0, y1 = int(ys.min()), int(ys.max())
    span_y = max(20, y1 - y0)
    rng = np.random.default_rng(seed + 505)

    # 1. Subtle RGB chromatic-aberration ghosting on alpha edges (never muddies interior!)
    if rgb_split_px > 0:
        out = arr.astype(np.float32)
        r_shift = np.roll(arr[:, :, 0], -rgb_split_px, axis=1).astype(np.float32)
        r_a = np.roll(arr[:, :, 3], -rgb_split_px, axis=1).astype(np.float32)
        b_shift = np.roll(arr[:, :, 2], rgb_split_px, axis=1).astype(np.float32)
        b_a = np.roll(arr[:, :, 3], rgb_split_px, axis=1).astype(np.float32)
        orig_a = arr[:, :, 3].astype(np.float32)
        # Only reveal split color right outside original silhouette edge
        edge_left = np.clip((r_a - orig_a) / 255.0, 0.0, 1.0) * 0.62
        edge_right = np.clip((b_a - orig_a) / 255.0, 0.0, 1.0) * 0.62
        out[:, :, 0] = np.clip(out[:, :, 0] + edge_left * np.maximum(165.0, r_shift), 0, 255)
        out[:, :, 2] = np.clip(out[:, :, 2] + edge_right * np.maximum(185.0, b_shift), 0, 255)
        out[:, :, 1] = np.clip(out[:, :, 1] + edge_right * 115.0, 0, 255)
        out[:, :, 3] = np.clip(orig_a + np.maximum(edge_left, edge_right) * 210.0, 0, 255)
        arr = out.astype(np.uint8)

    # 2. Thin horizontal optical scan-slices (total affected height < 14% so glyphs stay razor-legible!)
    for i in range(n_slices):
        band_y = int(y0 + ((i + 0.5) / max(1, n_slices)) * span_y + rng.uniform(-10, 10))
        bh = int(rng.integers(4, 10))
        shift = int(rng.choice([-1, 1]) * rng.integers(max(4, max_shift_px // 2), max_shift_px + 1))
        by0 = max(0, band_y)
        by1 = min(h, band_y + bh)
        if by1 > by0:
            arr[by0:by1] = np.roll(arr[by0:by1], shift, axis=1)

    return Image.fromarray(arr, mode="RGBA")


def _extract_detached_shards(
    rgba_im: Image.Image,
    seed: int,
    drift_dx: int = 28,
    n_shards: int = 7,
    glow_rgb: tuple[int, int, int] = (0, 245, 212),
) -> Image.Image:
    """Sample tiny angular fragments from the rendered letter surface and drift them outward with glow."""
    arr = np.asarray(rgba_im, dtype=np.uint8)
    h, w, _ = arr.shape
    ys, xs = np.where(arr[:, :, 3] > 180)
    if len(xs) < 300:
        return rgba_im
    x0, x1 = int(xs.min()), int(xs.max())
    y0, y1 = int(ys.min()), int(ys.max())
    rng = np.random.default_rng(seed + 909)

    shard_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for i in range(n_shards):
        # Concentrate fragments toward trailing edge (right if drift_dx>0 else spread)
        if drift_dx > 0:
            sx = int(x0 + rng.uniform(0.55, 0.98) * (x1 - x0))
        else:
            sx = int(x0 + rng.uniform(0.05, 0.95) * (x1 - x0))
        sy = int(y0 + rng.uniform(0.08, 0.92) * (y1 - y0))
        sw = int(rng.integers(14, 34))
        sh = int(rng.integers(10, 24))
        cx0, cy0 = max(0, sx - sw // 2), max(0, sy - sh // 2)
        cx1, cy1 = min(w, cx0 + sw), min(h, cy0 + sh)
        if cx1 - cx0 < 8 or cy1 - cy0 < 8:
            continue
        crop = rgba_im.crop((cx0, cy0, cx1, cy1))
        if float(np.mean(np.asarray(crop)[:, :, 3])) < 45.0:
            continue
        # Cut crop into crisp angular crystal triangle/quad
        tri = Image.new("L", crop.size, 0)
        td = ImageDraw.Draw(tri)
        cw, ch = crop.size
        pts = [
            (int(rng.uniform(0.0, 0.35) * cw), int(rng.uniform(0.0, 0.35) * ch)),
            (int(rng.uniform(0.65, 1.0) * cw), int(rng.uniform(0.05, 0.55) * ch)),
            (int(rng.uniform(0.30, 0.95) * cw), int(rng.uniform(0.65, 1.0) * ch)),
            (int(rng.uniform(0.0, 0.40) * cw), int(rng.uniform(0.55, 1.0) * ch)),
        ]
        td.polygon(pts, fill=235)
        c_arr = np.asarray(crop, dtype=np.uint8).copy()
        c_arr[:, :, 3] = ((c_arr[:, :, 3].astype(np.float32) * (np.asarray(tri, dtype=np.float32) / 255.0))).astype(np.uint8)
        frag = Image.fromarray(c_arr, mode="RGBA").rotate(float(rng.uniform(-32, 32)), resample=Image.Resampling.BICUBIC, expand=True)

        ox = int(cx0 + (drift_dx * rng.uniform(0.65, 2.2)) + rng.uniform(-16, 16))
        oy = int(cy0 + rng.uniform(-24, 24))
        if 0 <= ox < w - frag.width and 0 <= oy < h - frag.height:
            # Tiny luminous rim under fragment
            g_mask = frag.getchannel("A")
            glow_f = Image.new("RGBA", frag.size, (*glow_rgb, 0))
            glow_f.putalpha(g_mask.point(lambda v: int(v * 0.55)))
            glow_f = glow_f.filter(ImageFilter.GaussianBlur(3.0))
            shard_layer.alpha_composite(glow_f, (ox, oy))
            shard_layer.alpha_composite(frag, (ox, oy))

    return Image.alpha_composite(rgba_im, shard_layer)


def _apply_perspective_warp(rgba_im: Image.Image, tilt_deg: float = 0.0, perspective_skew: float = 0.0) -> Image.Image:
    """Apply controlled rotation + projective perspective homography on 2x supersampled RGBA layer."""
    out = rgba_im
    if abs(tilt_deg) >= 0.2:
        out = out.rotate(tilt_deg, resample=Image.Resampling.BICUBIC, expand=True)

    if abs(perspective_skew) >= 0.008:
        w, h = out.size
        # Slight heroic perspective wedge (left slightly taller or right advancing forward)
        dx = int(w * abs(perspective_skew) * 0.42)
        dy = int(h * abs(perspective_skew) * 0.65)
        # Map destination quad -> source quad for PIL PERSPECTIVE transform
        src_quad = [(0, 0), (w, 0), (w, h), (0, h)]
        if perspective_skew > 0:
            dst_quad = [(dx, dy), (w, 0), (w - dx // 2, h), (0, h - dy // 2)]
        else:
            dst_quad = [(0, 0), (w - dx, dy), (w, h - dy // 2), (dx // 2, h)]
        coeffs = _find_perspective_coeffs(dst_quad, src_quad)
        out = out.transform((w, h), Image.Transform.PERSPECTIVE, coeffs, resample=Image.Resampling.BICUBIC)
    return out


def _find_perspective_coeffs(
    dst_pts: list[tuple[float, float]],
    src_pts: list[tuple[float, float]],
) -> tuple[float, ...]:
    """Solve 8-parameter projective homography matrix mapping dst_pts -> src_pts for PIL Transform.PERSPECTIVE."""
    matrix = []
    for (x, y), (u, v) in zip(dst_pts, src_pts):
        matrix.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        matrix.append([0, 0, 0, x, y, 1, -v * x, -v * y])
    A = np.asarray(matrix, dtype=np.float64)
    B = np.asarray([c for pt in src_pts for c in pt], dtype=np.float64)
    res = np.linalg.lstsq(A, B, rcond=None)[0]
    return tuple(float(v) for v in res)


def _render_styled_text_block(
    seg: dict[str, Any],
    font_size_1x: int,
    seed: int,
    letter_spacing_1x: int = 0,
) -> tuple[Image.Image, dict[str, Any]]:
    """Render a single semantic typography segment at 2x supersampling with full 3D bevel, extrusion, material & FX."""
    text = str(seg.get("text") or "").strip().upper()
    if not text:
        return Image.new("RGBA", (2, 2), (0, 0, 0, 0)), {"w": 0, "h": 0}

    SS = 2  # 2x supersampling for crisp cinema anti-aliasing
    f_size = max(24, int(round(font_size_1x * SS)))
    font = load_font(str(seg.get("font_family") or "heavy_block"), f_size)
    effects = set(seg.get("effects") or [])
    per_letter_jitter = bool(seg.get("per_letter_jitter") or ("per_letter_jitter" in effects))
    spacing = int(round(letter_spacing_1x * SS))

    # 1. Measure text & render crisp high-res alpha mask (supports per-letter chaotic jitter OR clean tracking)
    dummy = ImageDraw.Draw(Image.new("L", (4, 4), 0))
    pad_x = int(f_size * 0.85)
    pad_y = int(f_size * 0.78)

    if per_letter_jitter:
        rng = np.random.default_rng(seed + 19)
        glyph_imgs: list[tuple[Image.Image, int]] = []
        total_w = 0
        max_gh = 0
        for ch in text:
            if ch == " ":
                total_w += int(f_size * 0.34)
                glyph_imgs.append((Image.new("L", (max(4, int(f_size * 0.34)), 4), 0), 0))
                continue
            gb = dummy.textbbox((0, 0), ch, font=font)
            gw, gh = max(4, gb[2] - gb[0]), max(4, gb[3] - gb[1])
            scale_j = float(rng.uniform(0.95, 1.07))
            ch_font = load_font(str(seg.get("font_family") or "heavy_block"), int(f_size * scale_j))
            gb2 = dummy.textbbox((0, 0), ch, font=ch_font)
            gw2, gh2 = max(4, gb2[2] - gb2[0]), max(4, gb2[3] - gb2[1])
            g_im = Image.new("L", (gw2 + 24, gh2 + 24), 0)
            ImageDraw.Draw(g_im).text((12 - gb2[0], 12 - gb2[1]), ch, font=ch_font, fill=255)
            ang = float(rng.uniform(-4.2, 4.2))
            g_rot = g_im.rotate(ang, resample=Image.Resampling.BICUBIC, expand=True)
            dy_j = int(rng.integers(-int(f_size * 0.045), int(f_size * 0.05)))
            glyph_imgs.append((g_rot, dy_j))
            total_w += g_rot.width - int(f_size * 0.06) + spacing
            max_gh = max(max_gh, g_rot.height + abs(dy_j) * 2)
        cw = max(64, total_w + pad_x * 2)
        ch = max(64, max_gh + pad_y * 2)
        mask_l = Image.new("L", (cw, ch), 0)
        cx = pad_x
        base_cy = ch // 2
        for g_rot, dy_j in glyph_imgs:
            if g_rot.height > 4:
                py = base_cy - g_rot.height // 2 + dy_j
                # Max-composite so tilted glyphs merge cleanly
                region = mask_l.crop((cx, py, cx + g_rot.width, py + g_rot.height))
                merged = ImageChops.lighter(region, g_rot)
                mask_l.paste(merged, (cx, py))
                cx += g_rot.width - int(f_size * 0.06) + spacing
            else:
                cx += g_rot.width
    else:
        if spacing != 0:
            total_w = 0
            max_h = 0
            boxes = []
            for ch in text:
                bb = dummy.textbbox((0, 0), ch, font=font)
                adv = max(int(f_size * 0.25), bb[2] - bb[0]) if ch != " " else int(f_size * 0.30)
                boxes.append((ch, bb, adv))
                total_w += adv + spacing
                max_h = max(max_h, bb[3] - bb[1])
            cw = max(64, total_w + pad_x * 2)
            ch = max(64, max_h + pad_y * 2)
            mask_l = Image.new("L", (cw, ch), 0)
            md = ImageDraw.Draw(mask_l)
            cx = pad_x
            top_y = (ch - max_h) // 2
            for ch_c, bb, adv in boxes:
                if ch_c != " ":
                    md.text((cx - bb[0], top_y - bb[1]), ch_c, font=font, fill=255)
                cx += adv + spacing
        else:
            bb = dummy.textbbox((0, 0), text, font=font)
            tw, th = max(4, bb[2] - bb[0]), max(4, bb[3] - bb[1])
            cw = max(64, tw + pad_x * 2)
            ch = max(64, th + pad_y * 2)
            mask_l = Image.new("L", (cw, ch), 0)
            ImageDraw.Draw(mask_l).text((pad_x - bb[0], (ch - th) // 2 - bb[1]), text, font=font, fill=255)

    # Optional Horror/Mystery physical edge roughening & wet drips
    if "edge_roughen" in effects:
        rng_e = np.random.default_rng(seed + 41)
        m_arr = np.asarray(mask_l, dtype=np.float32)
        noise = rng_e.normal(0.0, 26.0, size=(ch, cw)).astype(np.float32)
        edge_zone = (m_arr > 20) & (m_arr < 245)
        m_arr[edge_zone] = np.clip(m_arr[edge_zone] + noise[edge_zone], 0, 255)
        mask_l = Image.fromarray(m_arr.astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(0.6))
    if "melt_drips" in effects:
        mask_l = _apply_melt_drips(mask_l, seed=seed)

    alpha = np.asarray(mask_l, dtype=np.float32) / 255.0

    # 2. Compute smooth 3D bevel heightmap & Blinn-Phong surface normals
    # Multi-scale interior blur approximates exact Euclidean distance-to-edge smoothly
    h1 = np.asarray(mask_l.filter(ImageFilter.GaussianBlur(3.0)), dtype=np.float32) / 255.0
    h2 = np.asarray(mask_l.filter(ImageFilter.GaussianBlur(8.5)), dtype=np.float32) / 255.0
    h3 = np.asarray(mask_l.filter(ImageFilter.GaussianBlur(17.0)), dtype=np.float32) / 255.0
    height = np.clip((0.45 * h1 + 0.35 * h2 + 0.20 * h3) * alpha, 0.0, 1.0)
    # Plateau top so letters look chiseled/beveled rather than soft balloons!
    bevel_h = np.minimum(1.0, height * 1.55)

    gy, gx = np.gradient(bevel_h)
    b_str = float(seg.get("bevel_strength") or 3.4) * 3.8
    nx = -gx * b_str
    ny = -gy * b_str
    nz = np.ones_like(nx, dtype=np.float32)
    nlen = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    nx /= nlen
    ny /= nlen
    nz /= nlen

    # Key light from upper-left-front
    L_key = np.asarray([-0.42, -0.68, 0.60], dtype=np.float32)
    L_key /= np.linalg.norm(L_key)
    diff_key = np.clip(nx * L_key[0] + ny * L_key[1] + nz * L_key[2], 0.0, 1.0)
    # Halfway vector for glossy specular bevel ridge
    V_eye = np.asarray([0.0, 0.0, 1.0], dtype=np.float32)
    H_key = L_key + V_eye
    H_key /= np.linalg.norm(H_key)
    shininess = float(seg.get("shininess") or 48.0)
    spec_key = np.power(np.clip(nx * H_key[0] + ny * H_key[1] + nz * H_key[2], 0.0, 1.0), shininess)

    # Secondary bounce light from scene light source (e.g., smartphone below, diagonal beam on left, warm character on right)
    bounce_from = str(seg.get("bounce_from") or "bottom")
    if bounce_from == "bottom":
        L_bnc = np.asarray([0.15, 0.88, 0.44], dtype=np.float32)
    elif bounce_from == "left":
        L_bnc = np.asarray([-0.86, 0.22, 0.45], dtype=np.float32)
    elif bounce_from == "right":
        L_bnc = np.asarray([0.86, 0.15, 0.48], dtype=np.float32)
    else:
        L_bnc = np.asarray([0.0, -0.82, 0.56], dtype=np.float32)
    L_bnc /= np.linalg.norm(L_bnc)
    diff_bnc = np.clip(nx * L_bnc[0] + ny * L_bnc[1] + nz * L_bnc[2], 0.0, 1.0)

    # 3. Shade front face: Multi-Stop Gradient x Material Texture x Bevel Lighting + Specular + Scene Bounce!
    grad_dir = "diagonal" if "specular_sweep" in effects else "vertical"
    base_rgb = _make_multi_stop_gradient(ch, cw, list(seg.get("gradient_stops") or [(255, 255, 255), (210, 220, 235)]), direction=grad_dir)
    mat_mul, mat_spec = _generate_material_modulation(ch, cw, str(seg.get("material") or "brushed_titanium"), seed=seed)

    # Directional bevel shading (never darkens glyphs into mud: ambient 0.64 + diffuse 0.46)
    shade = (0.62 + 0.46 * diff_key)[:, :, None]
    lit_rgb = base_rgb * mat_mul * shade + mat_spec

    # Crisp specular bevel highlight along upper-lit edges
    lit_rgb += (spec_key * 138.0)[:, :, None]

    # Scene bounce light hugging bottom/side beveled edges + subtle lower-face wash!
    bounce_rgb = np.asarray(seg.get("bounce_rgb") or (0, 245, 212), dtype=np.float32)
    ys_m = np.where(alpha > 0.3)[0]
    y_min_m, y_max_m = (int(ys_m.min()), int(ys_m.max())) if len(ys_m) else (0, ch - 1)
    y_norm_glyph = np.clip((np.arange(ch, dtype=np.float32)[:, None] - y_min_m) / max(1.0, float(y_max_m - y_min_m)), 0.0, 1.0)
    if bounce_from == "bottom":
        bnc_weight = np.clip(diff_bnc * 0.72 + np.power(y_norm_glyph, 2.2) * 0.46, 0.0, 1.0)
    elif bounce_from == "right":
        xs_m = np.where(alpha > 0.3)[1]
        x_min_m, x_max_m = (int(xs_m.min()), int(xs_m.max())) if len(xs_m) else (0, cw - 1)
        x_norm_glyph = np.clip((np.arange(cw, dtype=np.float32)[None, :] - x_min_m) / max(1.0, float(x_max_m - x_min_m)), 0.0, 1.0)
        bnc_weight = np.clip(diff_bnc * 0.65 + np.power(x_norm_glyph, 2.5) * 0.34, 0.0, 1.0)
    else:
        bnc_weight = diff_bnc * 0.52

    if "scene_bounce_light" in effects:
        bnc_strength = 0.78
    else:
        bnc_strength = 0.38
    lit_rgb = lit_rgb * (1.0 - bnc_weight[:, :, None] * bnc_strength * 0.45) + bounce_rgb[None, None, :] * (bnc_weight[:, :, None] * bnc_strength)

    # Inner crisp highlight rim right inside top edge of letters (gives high-budget metallic/glass edge catchlight)
    eroded = np.asarray(mask_l.filter(ImageFilter.MinFilter(5)), dtype=np.float32) / 255.0
    inner_rim = np.clip(alpha - eroded, 0.0, 1.0)
    top_rim = inner_rim * np.clip(-ny * 0.9 + 0.35, 0.0, 1.0)
    lit_rgb += (top_rim * 95.0)[:, :, None]

    face_arr = np.zeros((ch, cw, 4), dtype=np.uint8)
    face_arr[:, :, :3] = np.clip(lit_rgb, 0, 255).astype(np.uint8)
    face_arr[:, :, 3] = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)
    face_im = Image.fromarray(face_arr, mode="RGBA")

    # Optional fracture cracks strictly inside letter surface
    if "cracks" in effects or "crystal_cracks" in effects:
        crack_dark = (14, 4, 18) if "cracks" in effects else (10, 32, 46)
        crack_glow = tuple(seg.get("rim_glow_rgb") or (255, 160, 40))
        face_im = _draw_cracks_onto_rgba(face_im, alpha, crack_rgb=crack_dark, glow_rgb=crack_glow, seed=seed, count=6)

    # 4. Build true 3D Shaded Extrusion Stack + Variable Outer Contour + Multi-Layer Shadow
    depth_2x = int(round(float(seg.get("extrusion_depth") or 16) * SS))
    vx, vy = seg.get("extrusion_vec") or (0.30, 0.94)
    ext_near = np.asarray(seg.get("extrusion_near") or (40, 48, 72), dtype=np.float32)
    ext_far = np.asarray(seg.get("extrusion_far") or (10, 12, 24), dtype=np.float32)
    rim_rgb = tuple(seg.get("rim_glow_rgb") or (0, 245, 212))
    stroke_rgb = tuple(seg.get("stroke_rgb") or (10, 10, 22))
    stroke_w = int(round(float(seg.get("stroke_width") or 5) * SS))

    # Build expanded canvas for extrusion + shadow + outer glow + shards
    extra = max(depth_2x + 70, 110)
    W_out, H_out = cw + extra * 2, ch + extra * 2
    comp = Image.new("RGBA", (W_out, H_out), (0, 0, 0, 0))

    # 4a. Optional Double-Exposure Ghost Echo (attention residue trailing behind the letters!)
    if "ghost_echo" in effects:
        echo_mask = mask_l.filter(ImageFilter.GaussianBlur(3.5))
        echo_col = seg.get("rim_glow_rgb") or (255, 200, 60)
        for step_i, (edx, edy, e_alpha) in enumerate(((26, -8, 0.28), (52, -14, 0.14))):
            e_layer = Image.new("RGBA", (cw, ch), (*echo_col, 0))
            e_layer.putalpha(echo_mask.point(lambda v, a=e_alpha: int(v * a)))
            comp.alpha_composite(e_layer, (extra + edx, extra + edy))

    # 4b. Wide atmospheric volumetric glow + Multi-layer directional cast shadow
    rim_layer = Image.new("RGBA", (cw, ch), (*rim_rgb, 0))
    rim_layer.putalpha(mask_l.point(lambda v: int(v * 0.42)))
    rim_blur = rim_layer.filter(ImageFilter.GaussianBlur(24.0))
    comp.alpha_composite(rim_blur, (extra + int(vx * depth_2x * 0.35), extra + int(vy * depth_2x * 0.35)))

    # Far soft cast shadow + near tight dark contact shadow
    sh_far = Image.new("RGBA", (cw, ch), (2, 4, 10, 0))
    sh_far.putalpha(mask_l.point(lambda v: int(v * 0.72)))
    sh_far = sh_far.filter(ImageFilter.GaussianBlur(20.0))
    comp.alpha_composite(sh_far, (extra + int(vx * (depth_2x + 18)), extra + int(vy * (depth_2x + 22))))

    sh_near = Image.new("RGBA", (cw, ch), (4, 6, 14, 0))
    sh_near.putalpha(mask_l.point(lambda v: int(v * 0.85)))
    sh_near = sh_near.filter(ImageFilter.GaussianBlur(7.0))
    comp.alpha_composite(sh_near, (extra + int(vx * (depth_2x + 6)), extra + int(vy * (depth_2x + 8))))

    # 4c. Outer sculpted contour behind extrusion (crisp separation against busy/bright backgrounds)
    if stroke_w > 0:
        dil = mask_l.filter(ImageFilter.MaxFilter(max(3, (stroke_w // 2) * 2 + 1)))
        st_im = Image.new("RGBA", (cw, ch), (*stroke_rgb, 0))
        st_im.putalpha(dil.point(lambda v: int(v * 0.94)))
        comp.alpha_composite(st_im, (extra + int(vx * depth_2x * 0.9), extra + int(vy * depth_2x * 0.9)))
        comp.alpha_composite(st_im, (extra, extra))

    # 4d. True stepped 3D solid extrusion walls (back-to-front shaded ramp with bright metallic side rim!)
    if depth_2x > 0 and "extrusion_3d" in effects:
        # Subtle side-wall luminance gradient across x/y so 3D sides look genuinely sculpted
        side_grad = _make_multi_stop_gradient(ch, cw, [tuple(int(c) for c in ext_near), tuple(int(c) for c in ext_far)], direction="diagonal")
        for step in range(depth_2x, 0, -1):
            t = step / float(depth_2x)  # 1.0 at back -> 0.0 at front
            col = ext_near * (1.0 - t) + ext_far * t
            # Slight glossy catchlight ring right behind front face (step <= 4)
            if step <= 4:
                col = col * 0.72 + np.asarray(rim_rgb, dtype=np.float32) * 0.35
            layer_rgb = np.clip(col[None, None, :] * 0.65 + side_grad * 0.35, 0, 255).astype(np.uint8)
            s_arr = np.zeros((ch, cw, 4), dtype=np.uint8)
            s_arr[:, :, :3] = layer_rgb
            s_arr[:, :, 3] = np.asarray(mask_l, dtype=np.uint8)
            s_im = Image.fromarray(s_arr, mode="RGBA")
            ox = extra + int(round(vx * step))
            oy = extra + int(round(vy * step))
            comp.alpha_composite(s_im, (ox, oy))

        # Tight dark ambient-occlusion bevel crease directly under front face (makes face POP!)
        crease = Image.new("RGBA", (cw, ch), (6, 8, 16, 0))
        crease.putalpha(mask_l.point(lambda v: int(v * 0.75)))
        comp.alpha_composite(crease, (extra + int(round(vx * 2)), extra + int(round(vy * 2))))

    # 4e. Optional kinetic horizontal speed streaks behind urgent text
    if "kinetic_streaks" in effects:
        ks = Image.new("RGBA", (W_out, H_out), (0, 0, 0, 0))
        kd = ImageDraw.Draw(ks)
        rng_k = np.random.default_rng(seed + 88)
        ys_t = np.where(alpha > 0.5)[0]
        xs_t = np.where(alpha > 0.5)[1]
        if len(xs_t) > 50:
            tx0, tx1 = extra + int(xs_t.min()), extra + int(xs_t.max())
            ty0, ty1 = extra + int(ys_t.min()), extra + int(ys_t.max())
            for _ in range(7):
                ly = int(rng_k.integers(ty0, max(ty0 + 2, ty1)))
                lx1 = tx0 + int(rng_k.integers(10, 60))
                lx0 = max(8, lx1 - int(rng_k.integers(70, 190)))
                kd.line([(lx0, ly), (lx1, ly)], fill=(*rim_rgb, 110), width=int(rng_k.integers(3, 7)))
        comp = Image.alpha_composite(ks.filter(ImageFilter.GaussianBlur(2.5)), comp)

    # 4f. Composite sculpted front face on top
    comp.alpha_composite(face_im, (extra, extra))

    # 4g. Controlled optical slice glitch + RGB split (for PSICOLOGIA / CAOS / RESIDUO)
    if "slice_glitch" in effects or "rgb_split" in effects:
        comp = _apply_controlled_slice_glitch(
            comp,
            seed=seed,
            n_slices=4 if "slice_glitch" in effects else 0,
            max_shift_px=13 if "slice_glitch" in effects else 0,
            rgb_split_px=5 if "rgb_split" in effects else 0,
        )

    # 4h. Detached crystalline / fractured shards drifting off edges
    if "detached_shards" in effects:
        comp = _extract_detached_shards(
            comp,
            seed=seed,
            drift_dx=34 if bounce_from == "right" else -26,
            n_shards=8,
            glow_rgb=rim_rgb,
        )

    # 4i. Selective atmospheric softness on outer edge (for TRISTEZA_NOSTALGIA)
    if "selective_edge_softness" in effects:
        soft = comp.filter(ImageFilter.GaussianBlur(4.0))
        comp = Image.blend(comp, soft, alpha=0.22)

    # 5. Controlled Perspective & Rotation
    tilt_deg = float(seg.get("tilt_deg") or 0.0)
    persp = float(seg.get("perspective_skew") or 0.0)
    comp = _apply_perspective_warp(comp, tilt_deg=tilt_deg, perspective_skew=persp)

    # Trim transparent padding tightly around visible solid/semi-solid alpha (prevents ghost margins causing awkward gaps!)
    a_trim = np.asarray(comp.getchannel("A"), dtype=np.uint8)
    ys_v, xs_v = np.where(a_trim > 26)
    if len(xs_v) > 20:
        pad_t = 14
        comp = comp.crop((
            max(0, int(xs_v.min()) - pad_t),
            max(0, int(ys_v.min()) - pad_t),
            min(comp.width, int(xs_v.max()) + pad_t),
            min(comp.height, int(ys_v.max()) + pad_t),
        ))
    else:
        bbox = comp.getbbox()
        if bbox:
            comp = comp.crop(bbox)
    out_w = max(2, comp.width // SS)
    out_h = max(2, comp.height // SS)
    final_1x = comp.resize((out_w, out_h), Image.Resampling.LANCZOS)

    # Measure material richness directly from front-face luminance variance (used by 8-axis evaluator)
    f_arr = np.asarray(face_im, dtype=np.float32)
    f_mask = f_arr[:, :, 3] > 180
    if int(np.sum(f_mask)) > 100:
        f_lum = 0.299 * f_arr[:, :, 0] + 0.587 * f_arr[:, :, 1] + 0.114 * f_arr[:, :, 2]
        face_lum_std = round(float(np.std(f_lum[f_mask])), 2)
        face_lum_range = round(float(np.percentile(f_lum[f_mask], 95) - np.percentile(f_lum[f_mask], 5)), 2)
    else:
        face_lum_std, face_lum_range = 0.0, 0.0

    return final_1x, {
        "w": out_w,
        "h": out_h,
        "font_size_1x": font_size_1x,
        "face_lum_std": face_lum_std,
        "face_lum_range": face_lum_range,
        "effects_applied": sorted(effects),
    }


# -------------------- 6. Scene Atmosphere, Particles & Depth Integration --------------------

def _add_organic_separation_veil(
    canvas: Image.Image,
    center: tuple[int, int],
    radii: tuple[int, int],
    color_rgb: tuple[int, int, int] = (4, 6, 14),
    alpha: float = 0.48,
) -> Image.Image:
    """Feather a soft elliptical cinematic shadow/glow veil behind text (ZERO boxy rectangles!)."""
    w, h = canvas.size
    veil = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    vd = ImageDraw.Draw(veil)
    cx, cy = center
    rx, ry = radii
    vd.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(*color_rgb, int(255 * alpha)))
    veil = veil.filter(ImageFilter.GaussianBlur(max(26, min(rx, ry) // 2)))
    return Image.alpha_composite(canvas, veil)


def _safe_uniform(rng: np.random.Generator, lo: float, hi: float) -> float:
    a, b = float(lo), float(hi)
    if b <= a:
        return a
    return float(rng.uniform(a, b))


def _safe_int(rng: np.random.Generator, lo: int, hi: int) -> int:
    a, b = int(lo), int(hi)
    if b <= a:
        return a
    return int(rng.integers(a, b))


def _render_integrated_particles(
    canvas: Image.Image,
    motif: str,
    text_boxes: list[tuple[int, int, int, int]],
    img_info: dict[str, Any],
    seed: int,
    layer_pass: str = "front",
) -> Image.Image:
    """Render cinematic scene-linked light beams, horror mist, editorial accents, or NONE when uncluttered design is best."""
    if not text_boxes or motif in ("none", "clean", ""):
        return canvas
    w, h = canvas.size
    rng = np.random.default_rng(seed + (1337 if layer_pass == "front" else 2771))
    p_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pd = ImageDraw.Draw(p_layer)
    glow_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_layer)

    if motif == "haunted_mist":
        # Organic eerie drifting horror fog + dark shadow wisps (NO neon sparkles!)
        tx0 = min(b[0] for b in text_boxes)
        ty0 = min(b[1] for b in text_boxes)
        tx1 = max(b[2] for b in text_boxes)
        ty1 = max(b[3] for b in text_boxes)
        if layer_pass == "back":
            for _ in range(7):
                mx = int(_safe_uniform(rng, max(0, tx0 - 90), min(w, tx1 + 90)))
                my = int(_safe_uniform(rng, max(20, ty0 - 20), min(h - 40, ty1 + 90)))
                rx = _safe_int(rng, 110, 220)
                ry = _safe_int(rng, 32, 68)
                col = (145, 22, 32, 54) if rng.random() < 0.45 else (112, 128, 124, 48)
                gd.ellipse([mx - rx, my - ry, mx + rx, my + ry], fill=col)
            glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(28.0))
        else:
            # Subtle low creeping fog veil grazing the bottom of horror letters
            for _ in range(4):
                mx = int(_safe_uniform(rng, tx0, max(tx0 + 20, tx1)))
                my = int(min(h - 30, ty1 + _safe_int(rng, -10, 32)))
                rx = _safe_int(rng, 90, 175)
                ry = _safe_int(rng, 18, 36)
                pd.ellipse([mx - rx, my - ry, mx + rx, my + ry], fill=(185, 198, 194, 34))
            p_layer = p_layer.filter(ImageFilter.GaussianBlur(18.0))

    elif motif == "gold_mint_glint":
        # Single restrained 24k coin specular gleam on upper corner of hero bullion text (ZERO confetti!)
        if layer_pass == "front":
            b0 = text_boxes[0]
            gx = b0[0] + int((b0[2] - b0[0]) * 0.22)
            gy = b0[1] + int((b0[3] - b0[1]) * 0.22)
            gd.ellipse([gx - 52, gy - 6, gx + 52, gy + 6], fill=(255, 220, 110, 110))
            gd.ellipse([gx - 6, gy - 32, gx + 6, gy + 32], fill=(255, 220, 110, 95))
            pd.ellipse([gx - 22, gy - 2, gx + 22, gy + 2], fill=(255, 252, 232, 210))
            pd.ellipse([gx - 4, gy - 4, gx + 4, gy + 4], fill=(255, 255, 255, 240))
            glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(6.0))
            p_layer = p_layer.filter(ImageFilter.GaussianBlur(1.2))

    elif motif == "red_editorial_accent":
        # Surgical crimson editorial tension bar beside/under dominant psychology text (clean, zero glitter)
        if layer_pass == "back":
            b0 = text_boxes[0]
            bar_x = max(18, b0[0] - 18)
            pd.rounded_rectangle([bar_x, b0[1] + 8, bar_x + 7, b0[3] - 8], radius=3, fill=(230, 57, 70, 220))
            gd.rounded_rectangle([bar_x - 4, b0[1] + 4, bar_x + 11, b0[3] - 4], radius=5, fill=(230, 57, 70, 90))
            glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(8.0))

    elif motif == "clock_phosphor_glow":
        # Soft nocturnal digital alarm LED phosphor bleed behind text
        if layer_pass == "back":
            tx0 = min(b[0] for b in text_boxes)
            ty0 = min(b[1] for b in text_boxes)
            tx1 = max(b[2] for b in text_boxes)
            ty1 = max(b[3] for b in text_boxes)
            gd.ellipse([tx0 - 30, ty0 - 16, tx1 + 30, ty1 + 24], fill=(255, 58, 48, 52))
            glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(28.0))

    elif motif == "blueprint_ticks":
        # Crisp scientific calibration corner brackets framing text
        if layer_pass == "front":
            tx0 = max(12, min(b[0] for b in text_boxes) - 14)
            ty0 = max(12, min(b[1] for b in text_boxes) - 10)
            tx1 = min(w - 12, max(b[2] for b in text_boxes) + 14)
            ty1 = min(h - 12, max(b[3] for b in text_boxes) + 10)
            col = (34, 211, 238, 175)
            L = 22
            for (cx, cy, dx, dy) in ((tx0, ty0, L, L), (tx1, ty0, -L, L), (tx0, ty1, L, -L), (tx1, ty1, -L, -L)):
                pd.line([(cx, cy), (cx + dx, cy)], fill=col, width=2)
                pd.line([(cx, cy), (cx, cy + dy)], fill=col, width=2)

    elif motif == "electric_siphon":
        # Soft organic upward plasma light rays matching the phone's exact -14 deg vertical beam angle (ZERO wireframe spiderwebs!)
        tx0 = min(b[0] for b in text_boxes)
        tx1 = max(b[2] for b in text_boxes)
        ty1 = max(b[3] for b in text_boxes)
        phone_cx, phone_cy = img_info.get("phone_glow", {}).get("center", (935, 535))
        if layer_pass == "back":
            for i in range(9):
                x_bot = int(phone_cx - 115 + i * 32 + _safe_uniform(rng, -10, 10))
                y_bot = int(min(h - 95, phone_cy - _safe_uniform(rng, 5, 45)))
                beam_h = int(max(95, y_bot - (ty1 - 36)))
                x_top = int(x_bot - beam_h * 0.24)
                y_top = max(80, y_bot - beam_h)
                col = (192, 82, 255) if i % 2 == 0 else (28, 224, 255)
                gd.line([(x_bot, y_bot), (x_top, y_top)], fill=(*col, _safe_int(rng, 38, 72)), width=_safe_int(rng, 10, 22))
                pd.line([(x_bot, y_bot), (x_top, y_top)], fill=(235, 220, 255, _safe_int(rng, 24, 48)), width=_safe_int(rng, 3, 6))
            glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(14.0))
            p_layer = p_layer.filter(ImageFilter.GaussianBlur(4.0))
        else:
            y_lo = min(h - 150, ty1 - 14)
            y_hi = max(y_lo + 20, min(h - 135, phone_cy - 18))
            for _ in range(26):
                sx = int(_safe_uniform(rng, tx0 + 18, max(tx0 + 28, tx1 - 12)))
                sy = int(_safe_uniform(rng, y_lo, y_hi))
                r = _safe_int(rng, 2, 5)
                col = (255, 224, 120) if rng.random() < 0.35 else ((218, 126, 255) if rng.random() < 0.55 else (82, 245, 255))
                gd.ellipse([sx - r * 3, sy - r * 3, sx + r * 3, sy + r * 3], fill=(*col, 88))
                pd.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 250, 242, 195))
            glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(6.0))
            p_layer = p_layer.filter(ImageFilter.GaussianBlur(1.2))

    elif motif == "chaos_embers_vs_calm_glints":
        left_b = text_boxes[0]
        if layer_pass == "back":
            for _ in range(22):
                sx = int(_safe_uniform(rng, max(24, left_b[0] - 42), min(645, left_b[2] + 42)))
                sy = int(_safe_uniform(rng, max(8, left_b[1] - 4), min(168, left_b[3] + 24)))
                r = _safe_int(rng, 2, 5)
                col = (255, 138, 42) if rng.random() < 0.7 else (220, 82, 255)
                gd.ellipse([sx - r * 3, sy - r * 3, sx + r * 3, sy + r * 3], fill=(*col, 92))
                pd.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 232, 165, 195))
            glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(6.0))
            p_layer = p_layer.filter(ImageFilter.GaussianBlur(1.4))
        elif len(text_boxes) >= 2:
            b_num = text_boxes[1]
            gx, gy = b_num[0] + int((b_num[2] - b_num[0]) * 0.24), b_num[1] + int((b_num[3] - b_num[1]) * 0.16)
            gd.ellipse([gx - 54, gy - 7, gx + 54, gy + 7], fill=(0, 245, 212, 95))
            gd.ellipse([gx - 18, gy - 18, gx + 18, gy + 18], fill=(165, 255, 248, 120))
            pd.ellipse([gx - 28, gy - 2, gx + 28, gy + 2], fill=(245, 255, 254, 185))
            pd.ellipse([gx - 4, gy - 4, gx + 4, gy + 4], fill=(255, 255, 255, 230))
            glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(6.0))
            p_layer = p_layer.filter(ImageFilter.GaussianBlur(1.5))

    elif motif == "glass_splinters":
        tx0 = min(b[0] for b in text_boxes)
        ty0 = min(b[1] for b in text_boxes)
        tx1 = max(b[2] for b in text_boxes)
        ty1 = max(b[3] for b in text_boxes)
        if layer_pass == "back":
            bx_lo = max(12, tx0 - 35)
            bx_hi = max(bx_lo + 40, min(w - 40, tx1 + 65))
            by_lo = max(30, ty0 - 45)
            by_hi = max(by_lo + 40, min(h - 55, ty1 + 65))
            for _ in range(20):
                bx = int(_safe_uniform(rng, bx_lo, bx_hi))
                by = int(_safe_uniform(rng, by_lo, by_hi))
                br = _safe_int(rng, 4, 14)
                col = (72, 208, 245) if rng.random() < 0.72 else (255, 198, 92)
                gd.ellipse([bx - br * 2, by - br * 2, bx + br * 2, by + br * 2], fill=(*col, 42))
                pd.ellipse([bx - br, by - br, bx + br, by + br], fill=(*col, 72))
            glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(10.0))
            p_layer = p_layer.filter(ImageFilter.GaussianBlur(3.5))
        else:
            top_b = text_boxes[0]
            sx_lo = max(20, top_b[2] - 24)
            sx_hi = min(w - 40, max(sx_lo + 28, top_b[2] + 62))
            sy_lo = max(40, top_b[1] - 12)
            sy_hi = max(sy_lo + 24, min(top_b[3] + 28, h - 140))
            for _ in range(11):
                sx = int(_safe_uniform(rng, sx_lo, sx_hi))
                sy = int(_safe_uniform(rng, sy_lo, sy_hi))
                sz = _safe_int(rng, 6, 15)
                ang = _safe_uniform(rng, -0.8, 0.8)
                pts = [
                    (int(sx + math.cos(ang) * sz), int(sy + math.sin(ang) * sz * 0.45)),
                    (int(sx + math.cos(ang + 2.2) * sz * 0.85), int(sy + math.sin(ang + 2.2) * sz * 0.6)),
                    (int(sx + math.cos(ang + 4.3) * sz * 0.75), int(sy + math.sin(ang + 4.3) * sz * 0.45)),
                ]
                col = (140, 240, 255) if rng.random() < 0.78 else (255, 212, 115)
                gd.polygon(pts, fill=(*col, 72))
                pd.polygon(pts, fill=(*col, 118))
            glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(5.0))
            p_layer = p_layer.filter(ImageFilter.GaussianBlur(1.2))

    elif motif == "crimson_embers" and layer_pass == "back":
        tx0, ty0 = min(b[0] for b in text_boxes), min(b[1] for b in text_boxes)
        tx1, ty1 = max(b[2] for b in text_boxes), max(b[3] for b in text_boxes)
        for _ in range(28):
            sx = int(_safe_uniform(rng, max(12, tx0 - 30), min(w - 20, tx1 + 30)))
            sy = int(_safe_uniform(rng, max(12, ty0 - 20), min(h - 60, ty1 + 45)))
            r = _safe_int(rng, 2, 5)
            gd.ellipse([sx - r * 3, sy - r * 3, sx + r * 3, sy + r * 3], fill=(255, 62, 34, 90))
            pd.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 215, 160, 195))
        glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(6.0))
        p_layer = p_layer.filter(ImageFilter.GaussianBlur(1.4))

    elif layer_pass == "back":
        tx0, ty0 = min(b[0] for b in text_boxes), min(b[1] for b in text_boxes)
        tx1, ty1 = max(b[2] for b in text_boxes), max(b[3] for b in text_boxes)
        for _ in range(16):
            bx = int(_safe_uniform(rng, max(16, tx0 - 24), min(w - 24, tx1 + 24)))
            by = int(_safe_uniform(rng, max(16, ty0 - 24), min(h - 80, ty1 + 30)))
            br = _safe_int(rng, 3, 8)
            gd.ellipse([bx - br * 2, by - br * 2, bx + br * 2, by + br * 2], fill=(175, 232, 255, 58))
            pd.ellipse([bx - br, by - br, bx + br, by + br], fill=(245, 252, 255, 115))
        glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(7.0))
        p_layer = p_layer.filter(ImageFilter.GaussianBlur(2.0))

    out = Image.alpha_composite(canvas, glow_layer)
    out = Image.alpha_composite(out, p_layer)
    return out


# -------------------- 7. Master Composition Engine --------------------

def _fit_segment_to_box(
    seg: dict[str, Any],
    max_w: int,
    max_h: int,
    init_size: int,
    seed: int,
    letter_spacing_1x: int = 0,
) -> tuple[Image.Image, dict[str, Any]]:
    """Render a styled segment and cleanly fit it within (max_w, max_h) without ever clipping edges."""
    sz = init_size
    im, meta = _render_styled_text_block(seg, font_size_1x=sz, seed=seed, letter_spacing_1x=letter_spacing_1x)
    if im.width > max_w or im.height > max_h:
        scale = min(max_w / max(1.0, float(im.width)), max_h / max(1.0, float(im.height)))
        new_sz = max(28, int(round(sz * scale * 0.96)))
        if abs(new_sz - sz) >= 4:
            im, meta = _render_styled_text_block(seg, font_size_1x=new_sz, seed=seed, letter_spacing_1x=letter_spacing_1x)
        if im.width > max_w or im.height > max_h:
            scale2 = min(max_w / max(1.0, float(im.width)), max_h / max(1.0, float(im.height)))
            im = im.resize((max(2, int(im.width * scale2)), max(2, int(im.height * scale2))), Image.Resampling.LANCZOS)
            meta["w"], meta["h"] = im.width, im.height
    return im, meta


def _apply_cinematic_base_grade(im_rgb: Image.Image) -> Image.Image:
    """Apply subtle cinema contrast, color depth & edge vignette without harming original artwork fidelity."""
    graded = ImageEnhance.Contrast(im_rgb).enhance(1.07)
    graded = ImageEnhance.Color(graded).enhance(1.06)
    arr = np.asarray(graded, dtype=np.float32)
    h, w, _ = arr.shape
    yy = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
    r2 = np.clip(xx * xx * 0.85 + yy * yy, 0.0, 1.6)
    vig = np.clip(1.0 - 0.16 * np.maximum(0.0, r2 - 0.35), 0.78, 1.0)
    arr *= vig[:, :, None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")


def render_cinematic_thumbnail_png(
    base_image_path: str,
    concept: dict[str, Any],
    episode_analysis: dict[str, Any],
    output_path: str,
    plan_override: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compose a 1280x720 PNG thumbnail using the full Cinematic Art-Direction Typography Engine."""
    if not base_image_path or not os.path.isfile(base_image_path):
        raise FileNotFoundError(f"Imagen base no encontrada: {base_image_path}")

    with Image.open(base_image_path) as raw:
        im_orig = ImageOps.exif_transpose(raw).convert("RGB")
        fitted_rgb = ImageOps.fit(
            im_orig,
            (THUMB_WIDTH, THUMB_HEIGHT),
            method=Image.Resampling.LANCZOS,
            centering=(0.5, 0.22),
        )

    img_info_live = analyze_image_for_typography(fitted_rgb)
    plan = plan_override or plan_cinematic_typography(concept, episode_analysis, fitted_rgb)
    layout_mode = str(plan.get("layout_mode") or "kinetic_anchor_stack")
    segments = list(plan.get("segments") or [])

    # Native 0-word / textless thumbnail support (never stamp veils or particles over a textless image)
    if layout_mode == "textless" or not segments:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        final_rgb = fitted_rgb.copy()
        final_rgb.save(output_path, format=THUMB_FORMAT, optimize=True)
        return {
            "ok": True,
            "path": output_path,
            "width": final_rgb.width,
            "height": final_rgb.height,
            "format": THUMB_FORMAT,
            "size_bytes": os.path.getsize(output_path),
            "source_engine": "f13_textless_artwork",
            "pending_nano_banana": False,
            "typography_plan": plan,
            "render_telemetry": {
                "engine_version": ENGINE_VERSION,
                "layout_mode": "textless",
                "textless": True,
                "primary_style": "SIN_TEXTO",
                "secondary_style": "",
                "hybrid_style_label": "SIN_TEXTO",
                "particle_motif": "none",
                "segments": [],
                "text_boxes": [],
                "text_coverage_pct": 0.0,
                "face_overlap_px": 0,
                "eye_overlap_px": 0,
                "clock_overlap_px": 0,
                "face_collision_detected": False,
            },
        }

    base_graded = _apply_cinematic_base_grade(fitted_rgb).convert("RGBA")
    canvas = base_graded.copy()
    seed_base = _deterministic_seed(plan.get("variant_id"), plan.get("overlay_text"), layout_mode)

    placed_boxes: list[tuple[int, int, int, int]] = []
    segment_metrics: list[dict[str, Any]] = []
    text_mask_union = Image.new("L", (THUMB_WIDTH, THUMB_HEIGHT), 0)

    def _paste_seg(im_seg: Image.Image, x: int, y: int, seg: dict[str, Any], meta: dict[str, Any]) -> None:
        # Clamp strictly inside safe frame margins (never cut letters at borders!)
        px = max(16, min(THUMB_WIDTH - im_seg.width - 16, int(x)))
        py = max(10, min(THUMB_HEIGHT - im_seg.height - 14, int(y)))
        canvas.alpha_composite(im_seg, (px, py))
        # Record union alpha mask for accurate evaluation
        a_ch = im_seg.getchannel("A")
        region = text_mask_union.crop((px, py, px + im_seg.width, py + im_seg.height))
        text_mask_union.paste(ImageChops.lighter(region, a_ch), (px, py))
        box = (px, py, px + im_seg.width, py + im_seg.height)
        placed_boxes.append(box)
        segment_metrics.append({
            "id": seg.get("id"),
            "text": seg.get("text"),
            "role": seg.get("role"),
            "material": seg.get("material"),
            "style_profile": seg.get("style_profile"),
            "box": list(box),
            **meta,
        })

    # ---------- LAYOUT 1: KINETIC ANCHOR STACK ----------
    if layout_mode == "kinetic_anchor_stack" and segments:
        # Respect ALL detected faces up to x=860 so text NEVER collides with a center/right-shifted character!
        left_face_clear = 602
        for f in img_info_live["detected_faces"]:
            if f["center_x"] < 840 and f["head_bbox"][1] < 410:
                left_face_clear = max(left_face_clear, min(860, int(f["head_bbox"][2]) + 22))
        zone_x0, zone_y0, zone_x1, zone_y1 = (left_face_clear, 28, 1248, 392)
        if plan.get("placement_zone") == "top_left_editorial":
            right_face_clear = 610
            for f in img_info_live["detected_faces"]:
                if f["center_x"] > 380 and f["head_bbox"][1] < 380:
                    right_face_clear = min(right_face_clear, max(360, int(f["head_bbox"][0]) - 22))
            zone_x0, zone_y0, zone_x1, zone_y1 = (38, 34, right_face_clear, 360)

        # Organic dark separation veil ONLY on dark/mid zones (never muddy bright/white zones)
        z_lum = float(np.mean(np.asarray(fitted_rgb.crop((zone_x0, zone_y0, zone_x1, zone_y1)).convert("L"), dtype=np.float32)))
        if z_lum < 155.0:
            canvas = _add_organic_separation_veil(
                canvas,
                center=((zone_x0 + zone_x1) // 2, (zone_y0 + zone_y1) // 2 + 12),
                radii=((zone_x1 - zone_x0) // 2 + 40, (zone_y1 - zone_y0) // 2 + 30),
                color_rgb=(4, 5, 14),
                alpha=0.38,
            )

        avail_w = zone_x1 - zone_x0
        if len(segments) >= 2:
            # Weight/role-driven vertical stack supporting 2 or 3 segments in exact reading order!
            rendered_rows: list[tuple[Image.Image, dict[str, Any], dict[str, Any]]] = []
            n_seg = len(segments)
            max_h_dom = 248 if n_seg == 2 else 172
            max_h_comp = 112 if n_seg == 2 else 82
            for idx_s, sg in enumerate(segments[:3]):
                is_dom = (str(sg.get("role") or "") in ("dominant", "dominant_impact", "dominant_fractured")) or (float(sg.get("weight") or 1.0) >= 1.1)
                init_sz = (174 if n_seg == 2 else 132) if is_dom else (62 if n_seg == 2 else 48)
                im_s, m_s = _fit_segment_to_box(
                    sg,
                    max_w=int(avail_w * (0.99 if is_dom else 0.90)),
                    max_h=max_h_dom if is_dom else max_h_comp,
                    init_size=init_sz,
                    seed=seed_base + 11 + idx_s * 13,
                    letter_spacing_1x=3 if is_dom else 2,
                )
                rendered_rows.append((im_s, m_s, sg))

            overlap_gap = 18 if n_seg == 2 else 10
            total_h = sum(r[0].height for r in rendered_rows) - overlap_gap * (len(rendered_rows) - 1)
            start_y = zone_y0 + max(0, ((zone_y1 - zone_y0) - total_h) // 2)
            preview_boxes: list[tuple[int, int, int, int]] = []
            cur_y = start_y
            placements: list[tuple[Image.Image, int, int, dict[str, Any], dict[str, Any]]] = []
            for im_s, m_s, sg in rendered_rows:
                px = zone_x0 + max(0, (avail_w - im_s.width) // 2)
                preview_boxes.append((px, cur_y, px + im_s.width, cur_y + im_s.height))
                placements.append((im_s, px, cur_y, sg, m_s))
                cur_y += im_s.height - overlap_gap
            canvas = _render_integrated_particles(canvas, str(plan.get("particle_motif") or "electric_siphon"), preview_boxes, img_info_live, seed_base, layer_pass="back")
            for im_s, px, py, sg, m_s in placements:
                _paste_seg(im_s, px, py, sg, m_s)
        else:
            s0 = segments[0]
            im0, m0 = _fit_segment_to_box(s0, max_w=avail_w, max_h=240, init_size=148, seed=seed_base + 11)
            _paste_seg(im0, zone_x0 + (avail_w - im0.width) // 2, zone_y0 + ((zone_y1 - zone_y0) - im0.height) // 2, s0, m0)

    # ---------- LAYOUT 2: DUAL WORLD CONTRAST (e.g. M2 "CAOS" fractured left vs "12 MINUTOS" precision glass right) ----------
    elif layout_mode == "dual_world_contrast" and segments:
        beam_x_top = int(img_info_live["diagonal_beam"].get("x_top") or 765)
        # Keep strict 0px clearance above both heads!
        left_head_top = 122
        right_head_top = 124
        for f in img_info_live["detected_faces"]:
            if f["center_x"] < 640:
                left_head_top = min(left_head_top, max(96, f["head_bbox"][1]))
            else:
                right_head_top = min(right_head_top, max(96, f["head_bbox"][1]))

        # Subtle dark atmospheric crown gradient at very top (0..185px) so BOTH words pop effortlessly at 168x94 without boxing!
        c_arr = np.zeros((THUMB_HEIGHT, THUMB_WIDTH, 4), dtype=np.uint8)
        for y in range(195):
            t = max(0.0, 1.0 - (y / 195.0))
            c_arr[y, :, 0] = 6
            c_arr[y, :, 1] = 6
            c_arr[y, :, 2] = 16
            c_arr[y, :, 3] = int(round((t ** 1.45) * 155))
        canvas = Image.alpha_composite(canvas, Image.fromarray(c_arr, mode="RGBA"))

        # LEFT WORLD: Fractured chaotic word (e.g., CAOS) strictly clear above EL_MANANA's crown (0px face overlap!)
        left_seg = segments[0]
        left_max_w = max(340, min(590, beam_x_top - 110))
        left_max_h = max(84, min(114, left_head_top - 10))
        im_left, m_left = _fit_segment_to_box(left_seg, max_w=left_max_w, max_h=left_max_h, init_size=92, seed=seed_base + 31, letter_spacing_1x=6)
        left_cx = min(350, (beam_x_top - 48) // 2)
        lx = max(32, left_cx - im_left.width // 2)
        ly = max(10, left_head_top - im_left.height - 6)

        # Render warm embers BEHIND CAOS first
        canvas = _render_integrated_particles(
            canvas,
            str(plan.get("particle_motif") or "chaos_embers_vs_calm_glints"),
            [(lx, ly, lx + im_left.width, ly + im_left.height)],
            img_info_live,
            seed_base,
            layer_pass="back",
        )
        _paste_seg(im_left, lx, ly, left_seg, m_left)

        # RIGHT WORLD: Sculpted precision numeral + bold frosted-glass unit ("12 MINUTOS") tightly paired, 0px head overlap!
        right_segs = segments[1:]
        right_x0 = max(beam_x_top + 18, 748)
        right_avail_w = THUMB_WIDTH - right_x0 - 24
        right_max_h = max(84, min(114, right_head_top - 10))
        if len(right_segs) >= 2:
            s_num, s_unit = right_segs[0], right_segs[1]
            im_num, m_num = _fit_segment_to_box(s_num, max_w=int(right_avail_w * 0.36), max_h=right_max_h, init_size=98, seed=seed_base + 43)
            im_unit, m_unit = _fit_segment_to_box(s_unit, max_w=int(right_avail_w * 0.64), max_h=int(right_max_h * 0.72), init_size=56, seed=seed_base + 57, letter_spacing_1x=2)
            gap = 12
            comb_w = im_num.width + gap + im_unit.width
            if comb_w > right_avail_w:
                sc = (right_avail_w - gap) / float(im_num.width + im_unit.width)
                im_num = im_num.resize((max(2, int(im_num.width * sc)), max(2, int(im_num.height * sc))), Image.Resampling.LANCZOS)
                im_unit = im_unit.resize((max(2, int(im_unit.width * sc)), max(2, int(im_unit.height * sc))), Image.Resampling.LANCZOS)
                m_num["w"], m_num["h"] = im_num.width, im_num.height
                m_unit["w"], m_unit["h"] = im_unit.width, im_unit.height
                comb_w = im_num.width + gap + im_unit.width
            rx_start = right_x0 + max(0, (right_avail_w - comb_w) // 2)
            ry_num = max(10, right_head_top - im_num.height - 6)
            ry_unit = ry_num + (im_num.height - im_unit.height) // 2 + 4
            _paste_seg(im_num, rx_start, ry_num, s_num, m_num)
            _paste_seg(im_unit, rx_start + im_num.width + gap, ry_unit, s_unit, m_unit)
        elif len(right_segs) == 1:
            sr = right_segs[0]
            im_r, m_r = _fit_segment_to_box(sr, max_w=right_avail_w, max_h=right_max_h, init_size=88, seed=seed_base + 43)
            _paste_seg(im_r, right_x0 + (right_avail_w - im_r.width) // 2, max(10, right_head_top - im_r.height - 6), sr, m_r)

        # Subtle foreground depth occlusion: let the glowing cyan diagonal beam shine cleanly ON TOP of any edge halo!
        beam_mask = img_info_live.get("_beam_mask")
        if beam_mask is not None and bool(np.any(beam_mask)):
            orig_arr = np.asarray(base_graded, dtype=np.uint8)
            bm_u8 = (beam_mask.astype(np.uint8) * 230)
            bm_im = Image.fromarray(bm_u8, mode="L").filter(ImageFilter.GaussianBlur(1.5))
            beam_rgba = Image.fromarray(orig_arr, mode="RGBA")
            beam_rgba.putalpha(bm_im)
            canvas = Image.alpha_composite(canvas, beam_rgba)

    # ---------- LAYOUT 3: VERTICAL CINEMATIC MONOLITH (strictly clearing hero head & orbiting elements!) ----------
    else:
        # Dynamically pull right edge clear of centered/right hero head + orbital halo so text never collides!
        right_clear = 508
        for f in img_info_live["detected_faces"]:
            if f["center_x"] >= 580:
                right_clear = min(right_clear, max(428, int(f["head_bbox"][0]) - 88))
        zone_x0, zone_y0, zone_x1, zone_y1 = (32, 120, right_clear, 590)
        if plan.get("placement_zone") == "bottom_left_editorial":
            zone_x0, zone_y0, zone_x1, zone_y1 = (32, 310, right_clear, 675)
        avail_w = zone_x1 - zone_x0

        dom_rim = tuple(segments[0].get("rim_glow_rgb") or (16, 128, 168)) if segments else (16, 128, 168)
        canvas = _add_organic_separation_veil(
            canvas,
            center=((zone_x0 + zone_x1) // 2, (zone_y0 + zone_y1) // 2),
            radii=(avail_w // 2 + 40, 245),
            color_rgb=(4, 6, 12),
            alpha=0.42,
        )
        canvas = _add_organic_separation_veil(
            canvas,
            center=(zone_x0 + avail_w // 2, zone_y0 + 165),
            radii=(avail_w // 2, 130),
            color_rgb=(dom_rim[0] // 2, dom_rim[1] // 2, dom_rim[2] // 2),
            alpha=0.16,
        )

        if len(segments) >= 2:
            # Weight/role-driven vertical monolith supporting 2 or 3 segments cleanly without ever clipping!
            n_seg = len(segments)
            rendered_rows_m: list[tuple[Image.Image, dict[str, Any], dict[str, Any]]] = []
            max_h_dom = 215 if n_seg == 2 else 156
            max_h_comp = 128 if n_seg == 2 else 92
            for idx_s, sg in enumerate(segments[:3]):
                is_dom = (str(sg.get("role") or "") in ("dominant", "dominant_impact", "dominant_fractured")) or (float(sg.get("weight") or 1.0) >= 1.1)
                init_sz = (124 if n_seg == 2 else 104) if is_dom else (72 if n_seg == 2 else 56)
                im_s, m_s = _fit_segment_to_box(
                    sg,
                    max_w=int(avail_w * (0.99 if is_dom else 0.90)),
                    max_h=max_h_dom if is_dom else max_h_comp,
                    init_size=init_sz,
                    seed=seed_base + 71 + idx_s * 13,
                    letter_spacing_1x=2 if is_dom else 6,
                )
                rendered_rows_m.append((im_s, m_s, sg))
            overlap_gap = 6
            total_h = sum(r[0].height for r in rendered_rows_m) - overlap_gap * (len(rendered_rows_m) - 1)
            start_y = zone_y0 + max(0, ((zone_y1 - zone_y0) - total_h) // 2)
            preview_boxes_m: list[tuple[int, int, int, int]] = []
            placements_m: list[tuple[Image.Image, int, int, dict[str, Any], dict[str, Any]]] = []
            cur_y = start_y
            for im_s, m_s, sg in rendered_rows_m:
                px = zone_x0 + max(0, (avail_w - im_s.width) // 2)
                preview_boxes_m.append((px, cur_y, px + im_s.width, cur_y + im_s.height))
                placements_m.append((im_s, px, cur_y, sg, m_s))
                cur_y += im_s.height - overlap_gap
            canvas = _render_integrated_particles(canvas, str(plan.get("particle_motif") or "glass_splinters"), preview_boxes_m, img_info_live, seed_base, layer_pass="back")
            for im_s, px, py, sg, m_s in placements_m:
                _paste_seg(im_s, px, py, sg, m_s)
        elif segments:
            s0 = segments[0]
            im0, m0 = _fit_segment_to_box(s0, max_w=avail_w, max_h=240, init_size=132, seed=seed_base + 71)
            _paste_seg(im0, zone_x0 + (avail_w - im0.width) // 2, zone_y0 + ((zone_y1 - zone_y0) - im0.height) // 2, s0, m0)

    # Front accent pass (rising sparks below FOCO / anamorphic lens glint on 12 / translucent glass drift shards on RESIDUO right edge)
    canvas = _render_integrated_particles(
        canvas,
        motif=str(plan.get("particle_motif") or "bokeh_motes"),
        text_boxes=placed_boxes,
        img_info=img_info_live,
        seed=seed_base,
        layer_pass="front",
    )

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    final_rgb = canvas.convert("RGB")
    final_rgb.save(output_path, format=THUMB_FORMAT, optimize=True)

    # Compute text-coverage & face-occlusion telemetry directly from exact rendered mask
    tm_arr = np.asarray(text_mask_union, dtype=np.float32) > 90.0
    text_coverage_pct = round(float(np.mean(tm_arr) * 100.0), 2)
    face_overlap_px = 0
    eye_overlap_px = 0
    for f in img_info_live["detected_faces"]:
        fx0, fy0, fx1, fy1 = f["head_bbox"]
        ex0, ey0, ex1, ey1 = f["eye_face_bbox"]
        face_overlap_px += int(np.sum(tm_arr[fy0:fy1, fx0:fx1]))
        eye_overlap_px += int(np.sum(tm_arr[ey0:ey1, ex0:ex1]))

    clock_overlap_px = int(np.sum(tm_arr[595:720, 1060:1280]))

    render_telemetry = {
        "engine_version": ENGINE_VERSION,
        "layout_mode": layout_mode,
        "textless": False,
        "primary_style": plan.get("primary_style"),
        "secondary_style": plan.get("secondary_style"),
        "hybrid_style_label": plan.get("hybrid_style_label"),
        "particle_motif": plan.get("particle_motif"),
        "segments": segment_metrics,
        "text_boxes": [list(b) for b in placed_boxes],
        "text_coverage_pct": text_coverage_pct,
        "face_overlap_px": face_overlap_px,
        "eye_overlap_px": eye_overlap_px,
        "clock_overlap_px": clock_overlap_px,
        "face_collision_detected": bool(eye_overlap_px > 0 or face_overlap_px > 400),
    }

    return {
        "ok": True,
        "path": output_path,
        "width": final_rgb.width,
        "height": final_rgb.height,
        "format": THUMB_FORMAT,
        "size_bytes": os.path.getsize(output_path),
        "source_engine": "nano_banana_2_1_cinematic_typography",
        "pending_nano_banana": False,
        "typography_plan": plan,
        "render_telemetry": render_telemetry,
    }


def _box_intersection_area(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> int:
    ix0, iy0 = max(a[0], b[0]), max(a[1], b[1])
    ix1, iy1 = min(a[2], b[2]), min(a[3], b[3])
    return max(0, ix1 - ix0) * max(0, iy1 - iy0)


def _render_flat_line_rgba(
    text: str,
    font_family: str,
    font_size_1x: int,
    fill_rgb: tuple[int, int, int],
    shadow_alpha: int = 165,
    shadow_dark: bool = True,
    stroke_rgb: tuple[int, int, int] | None = None,
    stroke_width_1x: int = 0,
    underline_rgb: tuple[int, int, int] | None = None,
) -> Image.Image:
    """Render a razor-sharp 2x supersampled flat editorial line (zero 3D bevel, zero sparkles)."""
    ss = 2
    sz = max(20, int(round(font_size_1x * ss)))
    font = load_font(font_family, sz)
    dummy = ImageDraw.Draw(Image.new("RGBA", (16, 16), (0, 0, 0, 0)))
    sw = max(0, int(round(stroke_width_1x * ss)))
    bbox = dummy.textbbox((0, 0), text, font=font, stroke_width=sw)
    tw, th = max(2, bbox[2] - bbox[0]), max(2, bbox[3] - bbox[1])
    pad_x = 28 * ss
    pad_top = 18 * ss
    pad_bot = (34 if underline_rgb else 24) * ss
    cw, ch = tw + pad_x * 2, th + pad_top + pad_bot
    layer = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    tx, ty = pad_x - bbox[0], pad_top - bbox[1]

    if shadow_alpha > 0:
        sh = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sh_col = (6, 8, 14, shadow_alpha) if shadow_dark else (255, 255, 255, min(140, shadow_alpha))
        sd.text((tx + 2 * ss, ty + 5 * ss), text, font=font, fill=sh_col, stroke_width=sw, stroke_fill=sh_col if sw else None)
        sh = sh.filter(ImageFilter.GaussianBlur(radius=6.0 * ss))
        layer = Image.alpha_composite(layer, sh)

    fg = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fg)
    fd.text(
        (tx, ty),
        text,
        font=font,
        fill=(*fill_rgb, 255),
        stroke_width=sw,
        stroke_fill=(*stroke_rgb, 255) if (stroke_rgb and sw > 0) else None,
    )
    if underline_rgb:
        uy0 = pad_top + th + 6 * ss
        uh = max(6, int(round(font_size_1x * 0.085))) * ss
        fd.rounded_rectangle([pad_x, uy0, pad_x + tw, uy0 + uh], radius=max(2, uh // 3), fill=(*underline_rgb, 255))

    layer = Image.alpha_composite(layer, fg)
    out = layer.resize((max(2, cw // ss), max(2, ch // ss)), Image.Resampling.LANCZOS)
    nz = out.getbbox()
    return out.crop(nz) if nz else out


def render_flat_editorial_thumbnail_png(
    base_image_path: str,
    concept: dict[str, Any],
    episode_analysis: dict[str, Any],
    output_path: str,
) -> dict[str, Any]:
    """Primary modern YouTube flat editorial typography renderer (0-word native, auto dark/light polarity, collision-proof)."""
    if not base_image_path or not os.path.isfile(base_image_path):
        raise FileNotFoundError(f"Imagen base no encontrada: {base_image_path}")

    with Image.open(base_image_path) as raw:
        im_orig = ImageOps.exif_transpose(raw).convert("RGB")
        fitted_rgb = ImageOps.fit(
            im_orig,
            (THUMB_WIDTH, THUMB_HEIGHT),
            method=Image.Resampling.LANCZOS,
            centering=(0.5, 0.22),
        )

    img_info = analyze_image_for_typography(fitted_rgb)
    if "texto_opcional" in concept:
        raw_overlay = concept.get("texto_opcional")
    else:
        raw_overlay = concept.get("texto_corto")
    overlay_text = "" if bool(concept.get("sin_texto")) else str(raw_overlay or "").strip()
    preserve_case = bool(concept.get("preserve_case", False))
    display_text = overlay_text if preserve_case else overlay_text.upper()

    # Collect protected boxes (detected faces + explicit user/scene protected boxes)
    protected_faces = list(img_info["detected_faces"])
    for pb in (concept.get("protected_boxes") or []):
        if isinstance(pb, (list, tuple)) and len(pb) == 4:
            bx = [int(v) for v in pb]
            protected_faces.append({"role": "PROTECTED", "head_bbox": bx, "eye_face_bbox": bx, "center_x": (bx[0] + bx[2]) // 2, "center_y": (bx[1] + bx[3]) // 2})

    # Native 0-word / textless path
    if not display_text:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        fitted_rgb.save(output_path, format=THUMB_FORMAT, optimize=True)
        plan = {
            "engine_version": "f13_editorial_flat_v1",
            "variant_id": str(concept.get("id") or ""),
            "overlay_text": "",
            "textless": True,
            "primary_style": "SIN_TEXTO",
            "secondary_style": "",
            "hybrid_style_label": "SIN_TEXTO (imagen pura)",
            "layout_mode": "textless",
            "placement_zone": "none",
            "particle_motif": "none",
            "segments": [],
            "narrative_justifications": [
                "Miniatura sin texto superpuesto: máxima claridad móvil; la imagen y el título actúan como unidad complementaria."
            ],
            "image_analysis": {k: v for k, v in img_info.items() if not k.startswith("_")},
            "mobile_legibility_budget": {
                "word_count": 0,
                "min_dominant_height_px": 0,
                "clock_br_reserved": [1060, 595, 1280, 720],
                "face_clearance_enforced": True,
            },
        }
        return {
            "ok": True,
            "path": output_path,
            "width": fitted_rgb.width,
            "height": fitted_rgb.height,
            "format": THUMB_FORMAT,
            "size_bytes": os.path.getsize(output_path),
            "source_engine": "f13_editorial_flat_textless",
            "pending_nano_banana": False,
            "typography_plan": plan,
            "render_telemetry": {
                "engine_version": "f13_editorial_flat_v1",
                "layout_mode": "textless",
                "textless": True,
                "primary_style": "SIN_TEXTO",
                "particle_motif": "none",
                "segments": [],
                "text_boxes": [],
                "text_coverage_pct": 0.0,
                "face_overlap_px": 0,
                "eye_overlap_px": 0,
                "clock_overlap_px": 0,
                "face_collision_detected": False,
            },
        }

    # Resolve candidate zones cleanly (avoiding faces AND bottom-right YouTube clock!)
    req_zone = _normalize_zona_hint(str(concept.get("zona_texto") or ""))
    clock_box = (1060, 595, 1280, 720)
    zone_defs: dict[str, tuple[int, int, int, int, str]] = {
        "top_right_impact": (660, 32, 1244, 385, "right"),
        "top_left_editorial": (44, 32, 620, 360, "left"),
        "left_monolith": (44, 110, 575, 610, "left"),
        "bottom_left_editorial": (44, 370, 620, 676, "left"),
        "upper_center": (160, 22, 1120, 210, "center"),
    }

    def _refine_zone_against_faces(z_name: str) -> tuple[int, int, int, int, str, int]:
        x0, y0, x1, y1, align = zone_defs[z_name]
        # Shrink horizontal edge slightly away from adjacent faces if helpful
        for f in protected_faces:
            fx0, fy0, fx1, fy1 = f["head_bbox"]
            if _box_intersection_area((x0, y0, x1, y1), (fx0, fy0, fx1, fy1)) > 0:
                if align == "right" and fx1 < 900:
                    x0 = max(x0, min(x1 - 240, fx1 + 24))
                elif align == "left" and fx0 > 380:
                    x1 = min(x1, max(x0 + 240, fx0 - 24))
        ov = sum(_box_intersection_area((x0, y0, x1, y1), tuple(f["head_bbox"])) for f in protected_faces)
        ov += _box_intersection_area((x0, y0, x1, y1), clock_box) * 2
        return (x0, y0, x1, y1, align, ov)

    candidate_order = [req_zone] if req_zone in zone_defs else []
    for zn in ("top_left_editorial", "top_right_impact", "left_monolith", "bottom_left_editorial", "upper_center"):
        if zn not in candidate_order:
            candidate_order.append(zn)

    best_zone_name = candidate_order[0]
    best_rect = _refine_zone_against_faces(best_zone_name)
    zone_auto_repositioned = False
    if best_rect[5] > 0:
        # Try other zones to find a 0-collision placement with high negative space
        scored_zones = []
        for zn in candidate_order:
            rx0, ry0, rx1, ry1, ralign, rov = _refine_zone_against_faces(zn)
            z_open = float((img_info["zones"].get(zn) or {}).get("openness_score", 50.0))
            scored_zones.append((rov, -z_open, zn, (rx0, ry0, rx1, ry1, ralign, rov)))
        scored_zones.sort(key=lambda t: (t[0], t[1]))
        if scored_zones[0][2] != best_zone_name:
            best_zone_name = scored_zones[0][2]
            best_rect = scored_zones[0][3]
            zone_auto_repositioned = True

    zx0, zy0, zx1, zy1, align, _ = best_rect
    avail_w = max(220, zx1 - zx0)
    avail_h = max(120, zy1 - zy0)

    # Split text into 1-2 clean visual lines
    if "|" in display_text:
        lines = [p.strip() for p in display_text.split("|") if p.strip()][:2]
    else:
        words = display_text.split()
        if len(words) <= 2 and len(display_text) <= 13:
            lines = [display_text] if align == "center" else ([words[0], words[1]] if len(words) == 2 and avail_w < 540 else [display_text])
        elif len(words) == 2:
            lines = [words[0], words[1]]
        elif len(words) == 3:
            lines = [" ".join(words[:2]), words[2]]
        else:
            mid = max(1, len(words) // 2)
            lines = [" ".join(words[:mid]), " ".join(words[mid:])]

    # Measure background luminance inside target box -> auto dark/light polarity
    crop_arr = np.asarray(fitted_rgb.crop((zx0, zy0, zx1, zy1)), dtype=np.float32)
    crop_lum = 0.299 * crop_arr[:, :, 0] + 0.587 * crop_arr[:, :, 1] + 0.114 * crop_arr[:, :, 2]
    z_mean_lum = float(np.mean(crop_lum))
    z_edge = float(np.mean(np.abs(np.diff(crop_lum, axis=1))) + np.mean(np.abs(np.diff(crop_lum, axis=0))))
    is_bright_zone = z_mean_lum >= 152.0

    explicit_style = str(concept.get("style_profile") or concept.get("estilo") or concept.get("estilo_tipografico") or "").strip().upper()
    font_pref = str(concept.get("font_style") or "").strip().lower()
    use_serif = font_pref == "serif" or explicit_style in ("TRISTEZA_NOSTALGIA", "EDITORIAL_SERIF")
    font_family = "editorial_serif" if use_serif else "heavy_block"

    accent_rgb = _hex_to_rgb(str(concept.get("accent_hex") or ("#DC2626" if is_bright_zone else "#FFD60A")), (255, 214, 10))
    primary_fill = (18, 22, 30) if is_bright_zone else (252, 253, 255)
    accent_dominant = bool(concept.get("accent_dominant", False))
    accent_underline = bool(concept.get("accent_underline", True))

    canvas = fitted_rgb.convert("RGBA")
    # Gentle local ambient contrast lift ONLY if dark/mid zone is visually busy (no opaque boxes, no neon)
    if not is_bright_zone and (z_mean_lum > 48.0 or z_edge > 6.0):
        canvas = _add_organic_separation_veil(
            canvas,
            center=((zx0 + zx1) // 2, (zy0 + zy1) // 2),
            radii=((zx1 - zx0) // 2 + 55, (zy1 - zy0) // 2 + 45),
            color_rgb=(6, 8, 14),
            alpha=0.38 if z_mean_lum > 72.0 else 0.24,
        )

    # Render lines fitted cleanly inside avail_w x avail_h
    rendered_lines: list[tuple[Image.Image, str, int, bool]] = []
    n_lines = len(lines)
    for idx_l, line_txt in enumerate(lines):
        is_dom = (idx_l == n_lines - 1)
        init_sz = (124 if n_lines == 1 else (112 if is_dom else 68))
        max_h_line = int(avail_h * (0.78 if n_lines == 1 else (0.58 if is_dom else 0.36)))
        fill_c = accent_rgb if (is_dom and accent_dominant) else primary_fill
        ul_c = accent_rgb if (is_dom and accent_underline and not accent_dominant) else None
        stroke_c = None if is_bright_zone else ((10, 12, 18) if z_edge > 9.0 else None)
        stroke_w = 3 if stroke_c else 0
        sz = init_sz
        im_l = _render_flat_line_rgba(
            line_txt, font_family, sz, fill_c,
            shadow_alpha=0 if is_bright_zone else 170,
            shadow_dark=True,
            stroke_rgb=stroke_c,
            stroke_width_1x=stroke_w,
            underline_rgb=ul_c,
        )
        if im_l.width > avail_w or im_l.height > max_h_line:
            sc = min(avail_w / max(1.0, float(im_l.width)), max_h_line / max(1.0, float(im_l.height)))
            sz = max(32, int(round(sz * sc * 0.96)))
            im_l = _render_flat_line_rgba(
                line_txt, font_family, sz, fill_c,
                shadow_alpha=0 if is_bright_zone else 170,
                shadow_dark=True,
                stroke_rgb=stroke_c,
                stroke_width_1x=stroke_w,
                underline_rgb=ul_c,
            )
            if im_l.width > avail_w or im_l.height > max_h_line:
                sc2 = min(avail_w / max(1.0, float(im_l.width)), max_h_line / max(1.0, float(im_l.height)))
                im_l = im_l.resize((max(2, int(im_l.width * sc2)), max(2, int(im_l.height * sc2))), Image.Resampling.LANCZOS)
        rendered_lines.append((im_l, line_txt, sz, is_dom))

    line_gap = 12
    total_h = sum(r[0].height for r in rendered_lines) + line_gap * max(0, len(rendered_lines) - 1)
    cur_y = zy0 + max(0, (avail_h - total_h) // 2)
    placed_boxes: list[tuple[int, int, int, int]] = []
    segment_metrics: list[dict[str, Any]] = []
    text_mask_union = Image.new("L", (THUMB_WIDTH, THUMB_HEIGHT), 0)

    for idx_l, (im_l, line_txt, sz, is_dom) in enumerate(rendered_lines):
        if align == "left":
            px = zx0
        elif align == "right":
            px = zx1 - im_l.width
        else:
            px = zx0 + max(0, (avail_w - im_l.width) // 2)
        px = max(20, min(THUMB_WIDTH - im_l.width - 20, px))
        py = max(16, min(THUMB_HEIGHT - im_l.height - 16, cur_y))
        canvas.alpha_composite(im_l, (px, py))
        a_ch = im_l.getchannel("A")
        reg = text_mask_union.crop((px, py, px + im_l.width, py + im_l.height))
        text_mask_union.paste(ImageChops.lighter(reg, a_ch), (px, py))
        box = (px, py, px + im_l.width, py + im_l.height)
        placed_boxes.append(box)
        segment_metrics.append({
            "id": "dominant" if is_dom else f"line_{idx_l}",
            "text": line_txt,
            "role": "dominant" if is_dom else "complement",
            "material": "editorial_flat_clean",
            "style_profile": explicit_style or "EDITORIAL_PLANO",
            "box": list(box),
            "w": im_l.width,
            "h": im_l.height,
            "font_size_1x": sz,
            "effects_applied": ["flat_supersampled_2x", "clean_shadow" if not is_bright_zone else "bright_polarity_ink"] + (["accent_underline"] if (is_dom and accent_underline and not accent_dominant) else []),
        })
        cur_y = py + im_l.height + line_gap

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    final_rgb = canvas.convert("RGB")
    final_rgb.save(output_path, format=THUMB_FORMAT, optimize=True)

    tm_arr = np.asarray(text_mask_union, dtype=np.float32) > 90.0
    text_coverage_pct = round(float(np.mean(tm_arr) * 100.0), 2)
    face_overlap_px = 0
    eye_overlap_px = 0
    for f in protected_faces:
        fx0, fy0, fx1, fy1 = f["head_bbox"]
        ex0, ey0, ex1, ey1 = f["eye_face_bbox"]
        face_overlap_px += int(np.sum(tm_arr[fy0:fy1, fx0:fx1]))
        eye_overlap_px += int(np.sum(tm_arr[ey0:ey1, ex0:ex1]))
    clock_overlap_px = int(np.sum(tm_arr[595:720, 1060:1280]))

    plan = {
        "engine_version": "f13_editorial_flat_v1",
        "variant_id": str(concept.get("id") or ""),
        "overlay_text": display_text,
        "textless": False,
        "primary_style": explicit_style or "EDITORIAL_PLANO",
        "secondary_style": "",
        "hybrid_style_label": f"EDITORIAL_PLANO ({'fondo claro' if is_bright_zone else 'fondo oscuro'})",
        "layout_mode": "editorial_flat_clean",
        "placement_zone": best_zone_name,
        "zone_auto_repositioned": zone_auto_repositioned,
        "requested_zone": req_zone or best_zone_name,
        "particle_motif": "none",
        "segments": segment_metrics,
        "narrative_justifications": [
            f"Tipografía plana moderna 2× supersampled en {best_zone_name} ({'tinta oscura sobre zona clara' if is_bright_zone else 'blanco limpio sobre zona oscura'}), sin bisel 3D ni partículas decorativas.",
            "Colocación verificada contra detección de rostros por componentes conexos y reserva del indicador de duración de YouTube.",
        ],
        "image_analysis": {k: v for k, v in img_info.items() if not k.startswith("_")},
        "mobile_legibility_budget": {
            "word_count": len([w for w in re.split(r"[\s|/]+", display_text) if w]),
            "min_dominant_height_px": 72,
            "clock_br_reserved": [1060, 595, 1280, 720],
            "face_clearance_enforced": True,
        },
    }
    return {
        "ok": True,
        "path": output_path,
        "width": final_rgb.width,
        "height": final_rgb.height,
        "format": THUMB_FORMAT,
        "size_bytes": os.path.getsize(output_path),
        "source_engine": "f13_editorial_flat_typography",
        "pending_nano_banana": False,
        "typography_plan": plan,
        "render_telemetry": {
            "engine_version": "f13_editorial_flat_v1",
            "layout_mode": "editorial_flat_clean",
            "textless": False,
            "primary_style": explicit_style or "EDITORIAL_PLANO",
            "particle_motif": "none",
            "segments": segment_metrics,
            "text_boxes": [list(b) for b in placed_boxes],
            "text_coverage_pct": text_coverage_pct,
            "face_overlap_px": face_overlap_px,
            "eye_overlap_px": eye_overlap_px,
            "clock_overlap_px": clock_overlap_px,
            "face_collision_detected": bool(eye_overlap_px > 0 or face_overlap_px > 400),
            "zone_auto_repositioned": zone_auto_repositioned,
        },
    }


# -------------------- 8. Anti-Gaming 8-Axis Evaluator --------------------

def _image_mad(path_a: str, path_b: str) -> float:
    with Image.open(path_a) as ia, Image.open(path_b) as ib:
        a = np.asarray(ia.convert("RGB").resize((160, 90), Image.Resampling.BILINEAR), dtype=np.float32)
        b = np.asarray(ib.convert("RGB").resize((160, 90), Image.Resampling.BILINEAR), dtype=np.float32)
    return round(float(np.mean(np.abs(a - b))), 2)


def evaluate_cinematic_thumbnail(
    png_path: str,
    concept: dict[str, Any],
    episode_analysis: dict[str, Any],
    typography_plan: dict[str, Any] | None = None,
    render_telemetry: dict[str, Any] | None = None,
    base_image_path: str = "",
) -> dict[str, Any]:
    """Evaluate a thumbnail across all 8 required axes with strict anti-gaming guards against flat/giant text."""
    issues: list[str] = []
    text = str(concept.get("texto_opcional") or concept.get("texto_corto") or "").strip().upper()
    clean_words = [w for w in re.split(r"[\s|/]+", text) if w]
    w_count = len(clean_words)
    plan = typography_plan or {}
    telem = render_telemetry or {}

    if not png_path or not os.path.isfile(png_path):
        raise FileNotFoundError(f"Miniatura a evaluar no encontrada: {png_path}")

    with Image.open(png_path) as raw_im:
        w, h = raw_im.size
        fmt = str(raw_im.format or "").upper()
        rgb = raw_im.convert("RGB")

    arr = np.asarray(rgb, dtype=np.float32)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    hsv = np.asarray(rgb.resize((320, 180), Image.Resampling.BILINEAR).convert("HSV"), dtype=np.float32)

    # Full-frame contrast & color dynamics
    p10, p90 = np.percentile(lum, [10, 90])
    lum_std = float(np.std(lum))
    contrast_score = int(max(10, min(100, round(float(p90 - p10) * 0.44 + lum_std * 0.45))))
    sat_p85 = float(np.percentile(hsv[:, :, 1], 85))
    color_pop = int(max(10, min(100, round((sat_p85 / 255.0) * 85.0 + float(np.mean(hsv[:, :, 1]) / 255.0) * 15.0))))

    # Measure multi-scale mobile legibility (426x240, 320x180, 168x94) specifically inside text regions when available
    boxes = list(telem.get("text_boxes") or [])
    scale_scores: dict[str, int] = {}
    for label, (sw, sh) in (("desktop_426x240", (426, 240)), ("mobile_320x180", (320, 180)), ("compact_168x94", (168, 94))):
        s_arr = np.asarray(rgb.resize((sw, sh), Image.Resampling.LANCZOS), dtype=np.float32)
        s_lum = 0.299 * s_arr[:, :, 0] + 0.587 * s_arr[:, :, 1] + 0.114 * s_arr[:, :, 2]
        if boxes:
            sx = sw / float(THUMB_WIDTH)
            sy = sh / float(THUMB_HEIGHT)
            box_scores = []
            for bx0, by0, bx1, by1 in boxes:
                rx0, ry0 = max(0, int(bx0 * sx)), max(0, int(by0 * sy))
                rx1, ry1 = min(sw, max(rx0 + 4, int(bx1 * sx))), min(sh, max(ry0 + 4, int(by1 * sy)))
                patch = s_lum[ry0:ry1, rx0:rx1]
                lp10, lp95 = np.percentile(patch, [10, 95])
                gx = np.abs(np.diff(patch, axis=1))
                gy = np.abs(np.diff(patch, axis=0))
                edge = float(np.mean(gx) + np.mean(gy)) if (gx.size and gy.size) else 0.0
                box_scores.append(max(25.0, min(100.0, float(lp95 - lp10) * 0.42 + edge * 1.45)))
            scale_scores[label] = int(round(min(100.0, sum(box_scores) / len(box_scores))))
        else:
            sp10, sp90 = np.percentile(s_lum, [10, 90])
            gx = np.abs(np.diff(s_lum, axis=1))
            gy = np.abs(np.diff(s_lum, axis=0))
            edge = float(np.mean(gx[:sh - 1, :] + gy[:, :sw - 1]))
            scale_scores[label] = int(max(30, min(100, round(float(sp90 - sp10) * 0.38 + edge * 2.1))))

    # Bottom-right YouTube clock zone safety (4:04 pill)
    clock_overlap = int(telem.get("clock_overlap_px") or 0)
    br_bright = float(np.mean(lum[595:720, 1060:1280] > 195.0))
    clock_safe = (clock_overlap == 0) and (br_bright < 0.24)
    if not clock_safe:
        issues.append("Riesgo de solape en esquina inferior derecha (reloj de YouTube).")

    # Detect actual text-vs-base delta if base image is supplied (verifies real materiality & prevents flat-template gaming!)
    segs = list(telem.get("segments") or [])
    materials_used = {str(s.get("material") or "") for s in segs if s.get("material")}
    effects_used = {e for s in segs for e in (s.get("effects_applied") or [])}
    face_stds = [float(s.get("face_lum_std") or 0.0) for s in segs if s.get("face_lum_std") is not None]
    face_ranges = [float(s.get("face_lum_range") or 0.0) for s in segs if s.get("face_lum_range") is not None]
    avg_mat_std = round(sum(face_stds) / len(face_stds), 2) if face_stds else 0.0
    avg_mat_range = round(sum(face_ranges) / len(face_ranges), 2) if face_ranges else 0.0

    # Measure font/height hierarchy ratio between segments
    seg_heights = [int(s.get("h") or 0) for s in segs if int(s.get("h") or 0) > 0]
    seg_fonts = [int(s.get("font_size_1x") or 0) for s in segs if int(s.get("font_size_1x") or 0) > 0]
    hierarchy_ratio = round(max(seg_fonts) / max(1.0, float(min(seg_fonts))), 2) if len(seg_fonts) >= 2 else (1.25 if len(seg_fonts) == 1 else 1.0)
    text_cov = float(telem.get("text_coverage_pct") or 0.0)

    # Anti-gaming detector: flat single-color template or giant brute-force text without craft!
    is_flat_template = (len(materials_used) == 0) or (avg_mat_std < 14.0 and avg_mat_range < 48.0) or ("extrusion_3d" not in effects_used and "bevel_relief" not in effects_used)
    is_oversized_brute = text_cov > 34.0
    if is_flat_template:
        issues.append("Tipografía plana o de plantilla genérica detectada (sin materialidad/volumen 3D real).")
    if is_oversized_brute:
        issues.append(f"Cobertura excesiva de texto ({text_cov:.1f}%): el tamaño gigante por sí solo no suma puntuación.")

    # ---- Axis 1: Impacto Visual (1..100) ----
    depth_bonus = 10 if ("extrusion_3d" in effects_used and "bevel_relief" in effects_used) else -14
    impacto_visual = int(max(20, min(100, round(0.48 * contrast_score + 0.34 * color_pop + 14 + depth_bonus))))
    if is_flat_template:
        impacto_visual = min(impacto_visual, 64)

    # ---- Axis 2: Legibilidad Móvil (1..100) ----
    leg_base = 0.25 * scale_scores["desktop_426x240"] + 0.35 * scale_scores["mobile_320x180"] + 0.40 * scale_scores["compact_168x94"]
    if w_count > 5:
        leg_base -= 22
        issues.append(f"Exceso de palabras para lectura móvil ({w_count} > 5).")
    if not clock_safe:
        leg_base -= 16
    legibilidad_movil = int(max(20, min(100, round(leg_base))))

    # ---- Axis 3: Jerarquía Tipográfica (1..100) ----
    jer_pts = 56
    if hierarchy_ratio >= 1.50:
        jer_pts += 24
    elif hierarchy_ratio >= 1.15:
        jer_pts += 16
    elif len(materials_used) >= 2:
        jer_pts += 14
    if len(materials_used) >= 2:
        jer_pts += 14
    elif len(materials_used) == 1:
        jer_pts += 6
    if len(segs) >= 2 and len({str(s.get("style_profile") or "") for s in segs}) >= 2:
        jer_pts += 6
    if is_flat_template:
        jer_pts = min(jer_pts, 52)
    if is_oversized_brute:
        jer_pts = min(jer_pts, 55)
    jerarquia_tipografica = int(max(20, min(100, jer_pts)))

    # ---- Axis 4: Integración Texto e Imagen (1..100) ----
    eye_ov = int(telem.get("eye_overlap_px") or 0)
    face_ov = int(telem.get("face_overlap_px") or 0)
    int_pts = 86
    if eye_ov > 25:
        int_pts -= 42
        issues.append(f"El texto invade zona de ojos/rostro ({eye_ov} px).")
    elif face_ov > 450:
        int_pts -= 18
        issues.append(f"El texto invade parte del rostro/cabeza ({face_ov} px).")
    else:
        int_pts += 6
    if plan.get("particle_motif"):
        int_pts += 4
    if any(e in effects_used for e in ("scene_bounce_light", "ghost_echo", "detached_shards", "frosted_glass")):
        int_pts += 4
    if is_flat_template:
        int_pts = min(int_pts, 60)
    integracion_texto_imagen = int(max(20, min(100, int_pts)))

    # ---- Axis 5: Coherencia con el Tema (1..100) ----
    coh_pts = 92
    if text in _BANNED_GENERIC_PHRASES:
        coh_pts -= 45
        issues.append(f"Frase genérica prohibida: '{text}'.")
    justs = list(plan.get("narrative_justifications") or [])
    if len(justs) >= 2:
        coh_pts += 5
    elif not justs:
        coh_pts -= 16
        issues.append("Falta justificación narrativa de los efectos tipográficos.")
    # Check no invented numbers contradicting script facts
    script_nums = {(f["unit"], f["value"]) for f in (episode_analysis.get("numeric_facts") or []) if isinstance(f, dict)}
    script_units = {f["unit"] for f in (episode_analysis.get("numeric_facts") or []) if isinstance(f, dict)}
    for m_num in re.finditer(r"\b(\d+)\s*(minuto|minutos|min|segundo|segundos|hora|horas|dia|dias|paso|pasos)\b", text, flags=re.I):
        val = int(m_num.group(1))
        u_raw = m_num.group(2).lower()
        u_norm = "minuto" if u_raw.startswith("min") else ("segundo" if u_raw.startswith("seg") else ("hora" if u_raw.startswith("hor") else ("dia" if u_raw.startswith("dia") else "paso")))
        if u_norm in script_units and (u_norm, val) not in script_nums:
            coh_pts -= 38
            issues.append(f"Número '{m_num.group(0)}' contradice el guion.")
    coherencia_tema = int(max(20, min(100, coh_pts)))

    # ---- Axis 7: Claridad del Mensaje (1..100) ----
    cla_pts = 95 if (1 <= w_count <= 4) else (76 if w_count == 5 else 48)
    # Check border clipping of text boxes
    clipped = any(b[0] < 6 or b[1] < 4 or b[2] > THUMB_WIDTH - 6 or b[3] > THUMB_HEIGHT - 6 for b in boxes)
    if clipped:
        cla_pts -= 26
        issues.append("Texto recortado contra los bordes de la imagen.")
    if scale_scores["compact_168x94"] < 65:
        cla_pts -= 18
        issues.append("Baja claridad del mensaje en vista móvil compacta 168x94.")
    claridad_mensaje = int(max(20, min(100, cla_pts)))

    # ---- Axis 8: Calidad de Ejecución (1..100) ----
    cal_pts = 52
    if w == THUMB_WIDTH and h == THUMB_HEIGHT and fmt == "PNG":
        cal_pts += 12
    else:
        issues.append(f"Formato/resolución inválida: {w}x{h} {fmt}.")
    if avg_mat_std >= 24.0 and avg_mat_range >= 75.0:
        cal_pts += 20
    elif avg_mat_std >= 15.0:
        cal_pts += 12
    if "extrusion_3d" in effects_used:
        cal_pts += 8
    if "bevel_relief" in effects_used:
        cal_pts += 6
    if not clipped and eye_ov == 0:
        cal_pts += 2
    if is_flat_template:
        cal_pts = min(cal_pts, 54)
    calidad_ejecucion = int(max(20, min(100, cal_pts)))

    # Axis 6 (diferenciacion_variantes) is finalized at suite level; single-variant default checks non-generic craft
    diferenciacion_default = 72 if (not is_flat_template and len(effects_used) >= 4) else 46

    axes = {
        "impacto_visual": min(75, impacto_visual),
        "legibilidad_movil": min(75, legibilidad_movil),
        "jerarquia_tipografica": min(75, jerarquia_tipografica),
        "integracion_texto_imagen": min(75, integracion_texto_imagen),
        "coherencia_tema": min(75, coherencia_tema),
        "diferenciacion_variantes": diferenciacion_default,
        "claridad_mensaje": min(75, claridad_mensaje),
        "calidad_ejecucion": min(75, calidad_ejecucion),
    }
    overall = _weighted_8axis_score(axes, is_flat_template=is_flat_template, is_oversized_brute=is_oversized_brute)

    return {
        "variant_id": str(concept.get("id") or plan.get("variant_id") or ""),
        "evaluation_scope": "TYPOGRAPHY_AND_LEGIBILITY_ONLY_NOT_CLICK_POTENTIAL",
        "ctr_prediction": None,
        "ctr_prediction_policy": "NO_PREDICTIVE_CTR_WITHOUT_REAL_ANALYTICS",
        "creative_review_required": True,
        "technical_typography_score_0_75": overall,
        "score_1_100": overall,
        "passed": len(issues) == 0 and overall >= 62,
        "axes": axes,
        "word_count": w_count,
        "issues": issues,
        "anti_gaming": {
            "flat_template_detected": is_flat_template,
            "oversized_brute_detected": is_oversized_brute,
            "hierarchy_ratio": hierarchy_ratio,
            "materials_used": sorted(materials_used),
            "avg_material_lum_std": avg_mat_std,
            "avg_material_lum_range": avg_mat_range,
            "text_coverage_pct": text_cov,
        },
        "mobile_scales": scale_scores,
        "pixel_metrics": {
            "width": w,
            "height": h,
            "format": fmt,
            "exact_1280x720": (w == THUMB_WIDTH and h == THUMB_HEIGHT),
            "contrast_score": contrast_score,
            "color_pop_score": color_pop,
            "mobile_168x94_score": scale_scores["compact_168x94"],
            "mobile_320x180_score": scale_scores["mobile_320x180"],
            "desktop_426x240_score": scale_scores["desktop_426x240"],
            "corner_br_safe": clock_safe,
            "eye_overlap_px": eye_ov,
            "face_overlap_px": face_ov,
            "visual_score": impacto_visual,
            "corner_safe_score": 98 if clock_safe else 52,
        },
    }


def _weighted_8axis_score(
    axes: dict[str, int],
    is_flat_template: bool = False,
    is_oversized_brute: bool = False,
) -> int:
    raw = (
        0.15 * axes["impacto_visual"]
        + 0.16 * axes["legibilidad_movil"]
        + 0.13 * axes["jerarquia_tipografica"]
        + 0.13 * axes["integracion_texto_imagen"]
        + 0.11 * axes["coherencia_tema"]
        + 0.10 * axes["diferenciacion_variantes"]
        + 0.10 * axes["claridad_mensaje"]
        + 0.12 * axes["calidad_ejecucion"]
    )
    score = int(max(1, min(75, round(raw))))
    if is_flat_template:
        score = min(score, 54)
    if is_oversized_brute:
        score = min(score, 58)
    return score


def evaluate_cinematic_suite(
    entries: list[dict[str, Any]],
    episode_analysis: dict[str, Any],
) -> dict[str, Any]:
    """Evaluate a 3-variant cinematic typography suite and compute true inter-variant differentiation."""
    per_var: list[dict[str, Any]] = []
    paths: dict[str, str] = {}
    styles: set[str] = set()
    layouts: set[str] = set()
    mat_sigs: set[tuple[str, ...]] = set()
    motifs: set[str] = set()

    for item in entries:
        vid = str(item.get("variant_id") or (item.get("concept") or {}).get("id") or "")
        png_p = str(item.get("png_path") or "")
        plan = item.get("typography_plan") or {}
        telem = item.get("render_telemetry") or {}
        ev = evaluate_cinematic_thumbnail(
            png_path=png_p,
            concept=item.get("concept") or {},
            episode_analysis=episode_analysis,
            typography_plan=plan,
            render_telemetry=telem,
            base_image_path=str(item.get("base_image_path") or ""),
        )
        per_var.append(ev)
        if png_p and os.path.isfile(png_p):
            paths[vid] = png_p
        if plan.get("hybrid_style_label"):
            styles.add(str(plan["hybrid_style_label"]))
        if plan.get("layout_mode"):
            layouts.add(str(plan["layout_mode"]))
        if plan.get("particle_motif"):
            motifs.add(str(plan["particle_motif"]))
        ms = tuple(sorted({str(s.get("material") or "") for s in (telem.get("segments") or []) if s.get("material")}))
        if ms:
            mat_sigs.add(ms)

    pairwise_mad: dict[str, float] = {}
    vids = sorted(paths.keys())
    for i in range(len(vids)):
        for j in range(i + 1, len(vids)):
            a, b = vids[i], vids[j]
            pairwise_mad[f"{a}_vs_{b}"] = _image_mad(paths[a], paths[b])

    min_mad = min(pairwise_mad.values()) if pairwise_mad else 0.0
    n_expected = max(1, len(entries))
    suite_issues: list[str] = []
    if len(layouts) < n_expected:
        suite_issues.append("Variantes comparten el mismo layout tipográfico.")
    if len(mat_sigs) < n_expected:
        suite_issues.append("Variantes repiten exactamente los mismos materiales tipográficos.")
    if len(styles) < n_expected:
        suite_issues.append("Variantes comparten la misma dirección estilística.")
    if pairwise_mad and min_mad < 15.0:
        suite_issues.append(f"Baja diferenciación visual entre variantes (min MAD={min_mad}).")

    diff_score = 75 if (not suite_issues and min_mad >= 35.0) else (68 if not suite_issues else 46)
    # Inject real suite differentiation score into each variant's axis 6 & recompute final weighted score
    for ev in per_var:
        ag = ev["anti_gaming"]
        ev["axes"]["diferenciacion_variantes"] = diff_score if not ag["flat_template_detected"] else min(48, diff_score)
        ev["score_1_100"] = _weighted_8axis_score(
            ev["axes"],
            is_flat_template=ag["flat_template_detected"],
            is_oversized_brute=ag["oversized_brute_detected"],
        )
        ev["technical_typography_score_0_75"] = ev["score_1_100"]
        ev["passed"] = len(ev["issues"]) == 0 and ev["score_1_100"] >= 62

    avg_score = int(round(sum(v["score_1_100"] for v in per_var) / max(1, len(per_var))))
    return {
        "ok": len(suite_issues) == 0 and all(v["passed"] for v in per_var),
        "evaluation_scope": "TYPOGRAPHY_AND_LEGIBILITY_ONLY_NOT_CLICK_POTENTIAL",
        "ctr_prediction": None,
        "ctr_prediction_policy": "NO_PREDICTIVE_CTR_WITHOUT_REAL_ANALYTICS",
        "auto_ctr_winner_allowed": False,
        "human_creative_selection_required": True,
        "engine_version": ENGINE_VERSION,
        "distinct_styles": len(styles),
        "distinct_layouts": len(layouts),
        "distinct_material_signatures": len(mat_sigs),
        "distinct_particle_motifs": len(motifs),
        "pairwise_visual_mad": pairwise_mad,
        "min_pairwise_mad": min_mad,
        "diferenciacion_score": diff_score,
        "technical_typography_suite_score_0_75": avg_score,
        "suite_score_1_100": avg_score,
        "suite_issues": suite_issues,
        "variants": per_var,
    }


# -------------------- 9. Visual Comparison Sheets (Before/After + Mobile Legibility) --------------------

def build_before_after_comparison_sheet(
    pairs: list[dict[str, Any]],
    output_path: str,
    title: str = "F13 | COMPARATIVA ANTES (PLANTILLA V1) vs DESPUÉS (TIPOGRAFÍA CINEMATOGRÁFICA V2)",
) -> str:
    """Create a high-res side-by-side Before vs After visual comparison sheet with clean headers above cards (zero text overlap)."""
    valid = [p for p in pairs if os.path.isfile(str(p.get("before_path") or "")) and os.path.isfile(str(p.get("after_path") or ""))]
    if not valid:
        return ""
    card_w, card_h = 560, 315
    sheet_w = 1210
    header_h = 104
    row_h = 374
    sheet_h = header_h + row_h * len(valid) + 24
    sheet = Image.new("RGB", (sheet_w, sheet_h), (12, 14, 20))
    dr = ImageDraw.Draw(sheet)
    f_hdr = load_font("precision_tech", 22)
    f_col = load_font("heavy_block", 15)
    f_lbl = load_font("modern_grotesk", 16)

    dr.text((28, 20), title, font=f_hdr, fill=(242, 246, 252))
    dr.line([(24, 58), (sheet_w - 24, 58)], fill=(45, 56, 74), width=2)
    # Column headers strictly ABOVE the cards so 100% of each thumbnail stays unobstructed!
    dr.rounded_rectangle([28, 68, 278, 96], radius=6, fill=(28, 30, 40))
    dr.text((40, 74), "ANTES (V1 — PLANTILLA)", font=f_col, fill=(200, 206, 222))
    dr.rounded_rectangle([622, 68, 982, 96], radius=6, fill=(10, 46, 52))
    dr.text((634, 74), "DESPUÉS (V2 — CINEMATOGRÁFICA)", font=f_col, fill=(0, 245, 212))

    for idx, p in enumerate(valid):
        y0 = header_h + idx * row_h
        vid = str(p.get("id") or f"M{idx+1}")
        desc = str(p.get("label") or "")
        dr.text((28, y0 + 6), f"{vid} · {desc}"[:115], font=f_lbl, fill=(0, 245, 212))
        with Image.open(p["before_path"]) as ib, Image.open(p["after_path"]) as ia:
            im_b = ib.convert("RGB").resize((card_w, card_h), Image.Resampling.LANCZOS)
            im_a = ia.convert("RGB").resize((card_w, card_h), Image.Resampling.LANCZOS)
        sheet.paste(im_b, (28, y0 + 34))
        sheet.paste(im_a, (622, y0 + 34))

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    sheet.save(output_path, format="PNG", optimize=True)
    return output_path
