"""Automated tests for Fábrica 13 Cinematic Typography Director Engine (0 external calls, 0 credits)."""

from __future__ import annotations

import hashlib
import os
import tempfile
import unittest

import numpy as np
from PIL import Image, ImageDraw

import thumbnail_engine_f13 as te
import thumbnail_typography_director as ttd

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EPISODE_DIR = os.path.join(REPO_ROOT, "videos", "20261124_181325_por_qu_ya_no_pod_s_concentrarte_m_s_de_die")
RAW_DIR = os.path.join(EPISODE_DIR, "miniaturas_seo", "_nano_banana_raw")


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _make_synthetic_scene(path: str, bg_rgb=(10, 14, 26), glow_rgb=(160, 80, 255)) -> str:
    im = Image.new("RGB", (1280, 720), bg_rgb)
    dr = ImageDraw.Draw(im)
    # Soft colorful glow area on lower-right to simulate scene lighting
    dr.ellipse([820, 420, 1140, 680], fill=glow_rgb)
    # Yellow character silhouette on left
    dr.ellipse([180, 130, 440, 420], fill=(255, 212, 0))
    im.save(path, format="PNG")
    return path


class TestF13CinematicTypographyEngine(unittest.TestCase):

    def test_01_all_six_style_profiles_exist_and_differ(self) -> None:
        expected = {
            "HORROR_MISTERIO",
            "PSICOLOGIA_CONFLICTO_MENTAL",
            "URGENCIA_ATENCION",
            "DISCIPLINA_MOTIVACION",
            "CIENCIA_CURIOSIDAD",
            "TRISTEZA_NOSTALGIA",
        }
        self.assertEqual(set(ttd.STYLE_PROFILES.keys()), expected)
        materials = {p["material"] for p in ttd.STYLE_PROFILES.values()}
        self.assertGreaterEqual(len(materials), 6, "Cada perfil base debe definir una materialidad distinta")
        for sid, spec in ttd.STYLE_PROFILES.items():
            self.assertTrue(spec.get("treatments"), f"Perfil {sid} sin tratamientos definidos")
            self.assertGreaterEqual(len(spec.get("gradient_stops") or []), 3)

    def test_02_narrative_planner_selects_distinct_profiles_for_different_genres(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            scene = _make_synthetic_scene(os.path.join(tmp, "scene.png"), bg_rgb=(8, 10, 18), glow_rgb=(40, 40, 60))
            with Image.open(scene) as im:
                p_horror = ttd.plan_cinematic_typography(
                    {"id": "H1", "enfoque": "MISTERIO", "emocion": "miedo y pesadilla oscura", "texto_opcional": "LA SOMBRA OCULTA", "accion": "terror nocturno"},
                    {"tema": "miedo oscuro pesadilla misterio nocturno"},
                    im,
                )
                p_sad = ttd.plan_cinematic_typography(
                    {"id": "S1", "enfoque": "NOSTALGIA", "emocion": "tristeza soledad melancolia", "texto_opcional": "EL VACÍO", "accion": "duelo y recuerdo"},
                    {"tema": "tristeza nostalgia soledad duelo pasado"},
                    im,
                )
                p_sci = ttd.plan_cinematic_typography(
                    {"id": "C1", "enfoque": "CIENCIA", "emocion": "curiosidad cientifica", "texto_opcional": "EFECTO DOPAMINA", "accion": "experimento neuronal"},
                    {"tema": "ciencia neurona experimento curiosidad datos"},
                    im,
                )
        self.assertEqual(p_horror["primary_style"], "HORROR_MISTERIO")
        self.assertEqual(p_sad["primary_style"], "TRISTEZA_NOSTALGIA")
        self.assertIn(p_sci["primary_style"], ("CIENCIA_CURIOSIDAD", "PSICOLOGIA_CONFLICTO_MENTAL"))
        self.assertTrue(len({p_horror["primary_style"], p_sad["primary_style"], p_sci["primary_style"]}) == 3)

    def test_03_horror_drips_and_nostalgia_render_clean_1280x720(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            scene = _make_synthetic_scene(os.path.join(tmp, "dark.png"), bg_rgb=(10, 6, 12), glow_rgb=(90, 20, 30))
            out_h = os.path.join(tmp, "horror.png")
            res_h = ttd.render_cinematic_thumbnail_png(
                scene,
                {"id": "H1", "enfoque": "MISTERIO", "emocion": "terror oscuridad miedo", "texto_opcional": "NO MIRES ATRÁS", "accion": "pesadilla peligrosa"},
                {"tema": "miedo pesadilla misterio oscuridad"},
                out_h,
            )
            self.assertTrue(res_h["ok"])
            self.assertEqual((res_h["width"], res_h["height"]), (1280, 720))
            self.assertEqual(res_h["format"], "PNG")
            all_fx = {e for s in res_h["render_telemetry"]["segments"] for e in s["effects_applied"]}
            self.assertIn("melt_drips", all_fx)
            self.assertIn("extrusion_3d", all_fx)

    def test_04_anti_gaming_evaluator_penalizes_flat_giant_template_text(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            flat_path = os.path.join(tmp, "flat_giant.png")
            im = Image.new("RGB", (1280, 720), (14, 16, 24))
            dr = ImageDraw.Draw(im)
            # Giant flat single-color text covering huge area with zero 3D material
            dr.rectangle([40, 120, 1240, 620], fill=(255, 255, 255))
            im.save(flat_path, format="PNG")

            ev = ttd.evaluate_cinematic_thumbnail(
                png_path=flat_path,
                concept={"id": "FLAT", "texto_opcional": "MIRA ESTO"},
                episode_analysis={"tema": "concentracion"},
                typography_plan={"narrative_justifications": []},
                render_telemetry={
                    "text_boxes": [[40, 120, 1240, 620]],
                    "text_coverage_pct": 48.0,
                    "eye_overlap_px": 0,
                    "face_overlap_px": 0,
                    "clock_overlap_px": 0,
                    "segments": [{
                        "id": "flat",
                        "text": "MIRA ESTO",
                        "material": "",
                        "font_size_1x": 180,
                        "h": 420,
                        "face_lum_std": 2.0,
                        "face_lum_range": 4.0,
                        "effects_applied": [],
                    }],
                },
            )
            self.assertFalse(ev["passed"])
            self.assertTrue(ev["anti_gaming"]["flat_template_detected"])
            self.assertTrue(ev["anti_gaming"]["oversized_brute_detected"])
            self.assertLessEqual(ev["score_1_100"], 64, "Texto plano gigante NO puede obtener puntaje alto")
            self.assertLessEqual(ev["axes"]["calidad_ejecucion"], 54)
            self.assertEqual(len(ev["axes"]), 8)

    def test_05_legacy_fallback_preserved_and_callable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            scene = _make_synthetic_scene(os.path.join(tmp, "scene.png"))
            out_leg = os.path.join(tmp, "legacy.png")
            out_cin = os.path.join(tmp, "cinematic.png")
            concept = {"id": "M1", "enfoque": "CONFLICTO", "texto_opcional": "TE ROBA EL FOCO", "zona_texto": "top_right", "accent_hex": "#FFD400", "secondary_hex": "#00F5D4"}
            res_leg = te.compose_editorial_thumbnail_png(scene, concept, out_leg, typography_mode="legacy")
            res_cin = te.compose_editorial_thumbnail_png(scene, concept, out_cin, typography_mode="cinematic")
            self.assertEqual(res_leg["typography_mode"], "legacy")
            self.assertEqual(res_cin["typography_mode"], "cinematic")
            self.assertEqual((res_leg["width"], res_leg["height"]), (1280, 720))
            self.assertEqual((res_cin["width"], res_cin["height"]), (1280, 720))
            self.assertGreater(ttd._image_mad(out_leg, out_cin), 2.0, "El modo cinematográfico debe diferir visualmente del fallback plano")

    def test_06_real_episode_raw_artworks_distinct_cinematic_directions_and_originals_intact(self) -> None:
        raw_m1 = os.path.join(RAW_DIR, "raw_M1_20261124_205540.png")
        raw_m2 = os.path.join(RAW_DIR, "raw_M2_20261124_205540.png")
        raw_m3 = os.path.join(RAW_DIR, "raw_M3_20261124_205540.png")
        if not (os.path.isfile(raw_m1) and os.path.isfile(raw_m2) and os.path.isfile(raw_m3)):
            self.skipTest("Originales Nano Banana del episodio activo no presentes")

        hashes_before = {p: _sha256(p) for p in (raw_m1, raw_m2, raw_m3)}
        analysis = te.analyze_episode_for_thumbnails(EPISODE_DIR)
        concepts = te.generate_thumbnail_concepts(EPISODE_DIR)["variantes"]

        with tempfile.TemporaryDirectory() as tmp:
            entries = []
            for v, raw_p in zip(concepts, (raw_m1, raw_m2, raw_m3)):
                out_p = os.path.join(tmp, f"cine_{v['id']}.png")
                res = te.compose_editorial_thumbnail_png(raw_p, v, out_p, episode_analysis=analysis, typography_mode="cinematic")
                self.assertEqual((res["width"], res["height"]), (1280, 720))
                self.assertEqual(res["format"], "PNG")
                self.assertEqual(res["render_telemetry"]["eye_overlap_px"], 0)
                self.assertEqual(res["render_telemetry"]["face_overlap_px"], 0)
                self.assertEqual(res["render_telemetry"]["clock_overlap_px"], 0)
                entries.append({
                    "variant_id": v["id"],
                    "concept": v,
                    "png_path": out_p,
                    "base_image_path": raw_p,
                    "typography_plan": res["typography_plan"],
                    "render_telemetry": res["render_telemetry"],
                })
            suite = ttd.evaluate_cinematic_suite(entries, analysis)
            self.assertTrue(suite["ok"], f"Suite falló: {suite}")
            self.assertEqual(suite["distinct_layouts"], 3)
            self.assertEqual(suite["distinct_styles"], 3)
            self.assertEqual(suite["distinct_material_signatures"], 3)
            self.assertGreaterEqual(suite["suite_score_1_100"], 88)
            for ev in suite["variants"]:
                self.assertTrue(ev["passed"], f"{ev['variant_id']} falló: {ev['issues']}")
                self.assertEqual(len(ev["axes"]), 8)
                self.assertGreaterEqual(ev["mobile_scales"]["compact_168x94"], 85)

        hashes_after = {p: _sha256(p) for p in (raw_m1, raw_m2, raw_m3)}
        self.assertEqual(hashes_before, hashes_after, "Las imágenes originales Nano Banana NO deben modificarse jamás")


if __name__ == "__main__":
    unittest.main()
