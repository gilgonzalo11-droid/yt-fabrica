#!/usr/bin/env python3
"""Tests unitarios enfocados para REINICIA Editorial Engine V1."""

from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

ENGINE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ENGINE_ROOT / "validators"))

from validate_editorial_package import compute_narration_sha256, validate_package  # noqa: E402


class EditorialEngineV1Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sample_path = ENGINE_ROOT / "examples" / "sample_editorial_package.v1.json"
        cls.sample_pkg = json.loads(cls.sample_path.read_text(encoding="utf-8"))
        cls.rubric = json.loads(
            (ENGINE_ROOT / "rubrics" / "editorial_rubric_100.json").read_text(encoding="utf-8")
        )

    def test_sample_package_validates_cleanly(self) -> None:
        result = validate_package(self.sample_pkg, ENGINE_ROOT)
        self.assertTrue(result["valid"], msg=f"Errores inesperados: {result['errors']}")
        self.assertEqual(result["errors"], [])

    def test_modifying_one_word_fails_narration_sha256(self) -> None:
        pkg = copy.deepcopy(self.sample_pkg)
        pkg["spoken_narration"]["blocks"][0]["narracion_exacta"] += " extra"
        result = validate_package(pkg, ENGINE_ROOT)
        self.assertFalse(result["valid"])
        self.assertTrue(any("narration_sha256" in e for e in result["errors"]))

    def test_unknown_component_sfx_personaje_and_long_screen_text_fail(self) -> None:
        pkg = copy.deepcopy(self.sample_pkg)
        pkg["visual_direction"]["scenes"][0]["component"] = "ComponenteInventado99"
        pkg["audio_direction"]["cues"][0]["sfx"] = "sfx/no_existe.wav"
        pkg["spoken_narration"]["blocks"][0]["personaje"] = "PERSONAJE_FALSO"
        pkg["visual_direction"]["scenes"][0]["screen_text"] = (
            "uno dos tres cuatro cinco seis siete ocho nueve diez"
        )
        result = validate_package(pkg, ENGINE_ROOT)
        self.assertFalse(result["valid"])
        joined = " | ".join(result["errors"])
        self.assertIn("component inexistente", joined)
        self.assertIn("sfx inexistente", joined)
        self.assertIn("personaje inválido", joined)
        self.assertIn("screen_text", joined)

    def test_out_of_range_duration_and_under_target_words_fail(self) -> None:
        pkg = copy.deepcopy(self.sample_pkg)
        pkg["target_duration"]["target_duration_min"] = 6.5
        pkg["spoken_narration"]["blocks"][0]["narracion_exacta"] = "Solo diez palabras aquí para romper el mínimo real."
        words = sum(len(b["narracion_exacta"].split()) for b in pkg["spoken_narration"]["blocks"])
        pkg["spoken_narration"]["total_words"] = words
        pkg["spoken_narration"]["narration_sha256"] = compute_narration_sha256(
            pkg["spoken_narration"]["blocks"]
        )
        result = validate_package(pkg, ENGINE_ROOT)
        self.assertFalse(result["valid"])
        joined = " | ".join(result["errors"])
        self.assertIn("8.0–20.0", joined)

    def test_rubric_weights_sum_to_100_and_critical_defect_vetoes_approval(self) -> None:
        total_max = sum(c["max_points"] for c in self.rubric["criteria"])
        self.assertEqual(total_max, 100)

        pkg = copy.deepcopy(self.sample_pkg)
        pkg["evaluations"]["total_score"] = 94
        pkg["evaluations"]["critical_defects"] = ["Afirmación clínica no verificada."]
        pkg["evaluations"]["approved"] = True
        result = validate_package(pkg, ENGINE_ROOT)
        self.assertFalse(result["valid"])
        self.assertTrue(any("critical_defects" in e for e in result["errors"]))

    def test_platform_adapters_reference_shared_core_without_divergence(self) -> None:
        platform_files = [
            "chatgpt.md",
            "chatgpt_instructions.txt",
            "claude.md",
            "claude_project_instructions.txt",
            "gemini.md",
            "gemini_gem_instructions.txt",
        ]
        for fname in platform_files:
            text = (ENGINE_ROOT / "platforms" / fname).read_text(encoding="utf-8")
            self.assertIn("SKILL.md", text, msg=f"{fname} debe referenciar SKILL.md")
            self.assertIn("f13_catalogs.json", text, msg=f"{fname} debe referenciar f13_catalogs.json")
            self.assertIn("editorial_rubric_100.json", text, msg=f"{fname} debe referenciar editorial_rubric_100.json")

    def test_catalog_contains_79_component_contracts(self) -> None:
        catalogs = json.loads((ENGINE_ROOT / "knowledge" / "f13_catalogs.json").read_text(encoding="utf-8"))
        self.assertEqual(len(catalogs["components"]), 79)
        contracts = catalogs.get("component_contracts") or {}
        self.assertEqual(set(contracts.keys()), set(catalogs["components"]))
        self.assertIsInstance(catalogs.get("property_shapes"), dict)
        self.assertGreater(len(catalogs["property_shapes"]), 20)
        for comp_name, row in contracts.items():
            self.assertIn("purpose", row, msg=comp_name)
            self.assertIn("accepted_properties", row, msg=comp_name)
            self.assertIn("required_property_groups", row, msg=comp_name)
            self.assertIn("narrative_functions", row, msg=comp_name)
            self.assertIn("safe_fallback", row, msg=comp_name)

    def test_canonical_units_partition_validates_and_rejects_bad_props_or_timestamps(self) -> None:
        pkg = copy.deepcopy(self.sample_pkg)
        b0 = pkg["spoken_narration"]["blocks"][0]
        text = b0["narracion_exacta"].strip()
        dot_pos = text.find(".")
        part1 = text[:dot_pos + 1].strip()
        part2 = text[dot_pos + 1:].strip()
        pkg["visual_direction"]["units"] = [
            {
                "unit_id": "B01_u01",
                "block_id": b0["block_id"],
                "narration": part1,
                "narrative_unit": "HOOK",
                "purpose": "Abrir con la fricción concreta del tema",
                "visual_concept": "Primer estado del bloque",
                "emotion": "Tensión",
                "component": "FrostedGlassCard",
                "properties": {"title": "Fricción invisible al empezar"},
                "screen_text": "Fricción invisible al empezar",
                "action": "Mostrar tarjeta limpia",
                "evolution": "Sostener foco sobre el concepto inicial",
                "camera": "push_in",
                "transition": "none",
                "continuity": {"from_unit": "", "relationship": "Apertura del bloque"},
                "emphasis": [],
                "sfx": [],
                "alternatives": [
                    {
                        "component": "SceneNarrative",
                        "properties": {"explicitSubtext": part1},
                        "reason": "Preservar frase completa si cambia el formato",
                    }
                ],
            },
            {
                "unit_id": "B01_u02",
                "block_id": b0["block_id"],
                "narration": part2,
                "narrative_unit": "CONTEXTO",
                "purpose": "Completar la premisa del bloque padre",
                "visual_concept": "Desarrollo continuo del mismo bloque",
                "emotion": "Claridad",
                "component": "SceneNarrative",
                "properties": {"explicitSubtext": part2},
                "screen_text": "",
                "action": "Continuar desde la unidad anterior",
                "evolution": "Desplegar contexto completo sin recortes",
                "camera": "static",
                "transition": "dissolve",
                "continuity": {"from_unit": "B01_u01", "relationship": "Continúa el argumento inicial"},
                "emphasis": [],
                "sfx": [],
                "alternatives": [],
            },
        ]
        res_ok = validate_package(pkg, ENGINE_ROOT)
        self.assertTrue(res_ok["valid"], msg=f"Errores inesperados en visual_direction.units: {res_ok['errors']}")
        self.assertEqual(res_ok["summary"]["units_count"], 2)

        # Reject invented timestamp inside canonical units
        pkg_ts = copy.deepcopy(pkg)
        pkg_ts["visual_direction"]["units"][0]["start_sec"] = 0.0
        res_ts = validate_package(pkg_ts, ENGINE_ROOT)
        self.assertFalse(res_ts["valid"])
        self.assertTrue(any("visual_direction.units" in e for e in res_ts["errors"]))

        # Reject unknown component property
        pkg_prop = copy.deepcopy(pkg)
        pkg_prop["visual_direction"]["units"][0]["properties"]["propiedadInventada"] = "x"
        res_prop = validate_package(pkg_prop, ENGINE_ROOT)
        self.assertFalse(res_prop["valid"])
        self.assertTrue(any("propiedades no admitidas" in e for e in res_prop["errors"]))

    def test_visual_units_compatible_extension_validates_and_rejects_defects(self) -> None:
        pkg = copy.deepcopy(self.sample_pkg)
        b0 = pkg["spoken_narration"]["blocks"][0]
        b0_text = b0["narracion_exacta"]
        first_sent = b0_text.split(".")[0].strip() + "."
        pkg["visual_direction"]["visual_units"] = [
            {
                "unit_id": "U001",
                "block_id": b0["block_id"],
                "narration_fragment": first_sent,
                "narrative_intent": "Abrir con fricción cotidiana concreta",
                "narrative_unit": "HOOK",
                "concept": "Carga cognitiva invisible al iniciar el día",
                "emotion": "tension",
                "component": "FrostedGlassCard",
                "properties": {
                    "title": "Fricción invisible al empezar",
                    "nodes": [
                        {"step": 1, "label": "Decisión abierta", "sublabel": "Consume energía antes de actuar"},
                    ],
                },
                "screen_text": "",
                "visual_action": "Tarjeta translúcida entra desde foco limpio",
                "visual_evolution": "Resalta el nodo principal al cierre de la frase",
                "camera": "push_in",
                "transition": "none",
                "continuity_with_prev": "apertura",
                "emphasis": "high",
                "sfx": "sfx/pop_reveal.wav",
                "alternatives": ["PaperHighlightCard", "OnionLayersZoomCard"],
            }
        ]
        res_ok = validate_package(pkg, ENGINE_ROOT)
        self.assertTrue(res_ok["valid"], msg=f"Errores inesperados en visual_units: {res_ok['errors']}")
        self.assertEqual(res_ok["summary"]["visual_units_count"], 1)

        # Reject invented definitive timestamp
        pkg_bad_time = copy.deepcopy(pkg)
        pkg_bad_time["visual_direction"]["visual_units"][0]["start_sec"] = 0.0
        pkg_bad_time["visual_direction"]["visual_units"][0]["end_sec"] = 5.5
        res_t = validate_package(pkg_bad_time, ENGINE_ROOT)
        self.assertFalse(res_t["valid"])
        self.assertTrue(any("timestamp" in e.lower() or "start_sec" in e for e in res_t["errors"]))

        # Reject non-verbatim narration_fragment
        pkg_bad_frag = copy.deepcopy(pkg)
        pkg_bad_frag["visual_direction"]["visual_units"][0]["narration_fragment"] = "Texto completamente inventado fuera del bloque."
        res_f = validate_package(pkg_bad_frag, ENGINE_ROOT)
        self.assertFalse(res_f["valid"])
        self.assertTrue(any("narration_fragment" in e for e in res_f["errors"]))

        # Reject dangling screen_text and placeholder prop leak
        pkg_bad_props = copy.deepcopy(pkg)
        pkg_bad_props["visual_direction"]["visual_units"][0]["screen_text"] = "No es falta de"
        pkg_bad_props["visual_direction"]["visual_units"][0]["properties"]["nodes"] = [{"step": 1, "label": "Clave 1"}]
        pkg_bad_props["visual_direction"]["visual_units"][0]["alternatives"] = ["FakeComponent99"]
        res_p = validate_package(pkg_bad_props, ENGINE_ROOT)
        self.assertFalse(res_p["valid"])
        joined = " | ".join(res_p["errors"])
        self.assertIn("conector incompleto", joined)
        self.assertIn("placeholder prohibido", joined)
        self.assertIn("alternativa inexistente", joined)


if __name__ == "__main__":
    unittest.main()
