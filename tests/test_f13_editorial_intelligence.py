"""Offline editorial contract tests: evidence, safety, history and integration."""
import copy
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import thumbnail_copy_director as cd
import thumbnail_engine_f13 as engine
import thumbnail_editorial_intelligence as editorial
import thumbnail_audience_intelligence as audience
import thumbnail_promise_alignment as alignment

# Casos locales independientes de la antigua suite de copy y de videos de producción.
SYNTHETIC_TOPICS = [
    ("atencion", "Por qué pierdes la concentración", "Recuperar el foco", [
        {"beat_type": "hook", "texto_pantalla": "¿Otra interrupción?", "narracion_exacta": "Cuando llega una notificación, vuelves a perder el hilo de tu lectura."},
        {"beat_type": "conflicto", "texto_pantalla": "Solo un mensaje", "narracion_exacta": "La excusa de treinta segundos parece inocente, pero revisar el celular interrumpe tu trabajo."},
        {"beat_type": "explicacion", "texto_pantalla": "Atención atrapada", "narracion_exacta": "El residuo de atención te cuesta tiempo porque sigues pensando en el mensaje."},
        {"beat_type": "solucion", "texto_pantalla": "Celular lejos", "narracion_exacta": "Deja el teléfono en otra habitación para recuperar el foco."},
        {"beat_type": "contraste", "texto_pantalla": "Silencio | Notificaciones", "narracion_exacta": "Silencio versus Notificaciones."},
    ]),
    ("inicio", "Cómo empezar sin motivación", "Dar el primer paso", [
        {"beat_type": "hook", "texto_pantalla": "El cursor inmóvil", "narracion_exacta": "Cuando abres el documento, buscas las palabras perfectas y terminas cerrándolo."},
        {"beat_type": "conflicto", "texto_pantalla": "La página vacía", "narracion_exacta": "Quieres escribir pero la página en blanco te paraliza."},
        {"beat_type": "explicacion", "texto_pantalla": "Perfección paralizante", "narracion_exacta": "La exigencia de perfección provoca evitación."},
        {"beat_type": "solucion", "texto_pantalla": "Primera frase", "narracion_exacta": "Escribe una primera frase imperfecta."},
        {"beat_type": "contraste", "texto_pantalla": "Perfección | Borrador feo", "narracion_exacta": "Perfección versus Borrador feo."},
    ]),
    ("limites", "Por qué dices que sí a todo", "Recuperar tu tiempo", [
        {"beat_type": "hook", "texto_pantalla": "Tu tarde perdida", "narracion_exacta": "Si respondes por impulso a cada petición, el tiempo para ti desaparece."},
        {"beat_type": "conflicto", "texto_pantalla": "Otro favor", "narracion_exacta": "Aceptas otro favor pero cancelas tus planes."},
        {"beat_type": "explicacion", "texto_pantalla": "Miedo al rechazo", "narracion_exacta": "El miedo al rechazo genera compromisos innecesarios."},
        {"beat_type": "solucion", "texto_pantalla": "Consulta tu agenda", "narracion_exacta": "Revisa tu agenda antes de responder."},
        {"beat_type": "contraste", "texto_pantalla": "Agenda llena | Tiempo libre", "narracion_exacta": "Agenda llena versus Tiempo libre."},
    ]),
]


class EditorialTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.registry = self.root / "copy_registry.json"
        self.env = patch.dict(os.environ, {"F13_COPY_REGISTRY_PATH": str(self.registry)})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.temp.cleanup()

    def episode(self, index=0):
        pid, title, promise, blocks = SYNTHETIC_TOPICS[index]
        root = self.root / pid
        root.mkdir(exist_ok=True)
        editorial.write_artifact(root / "guion_estructurado.json", {"idea": {"tema": title, "promesa": promise}, "blocks": blocks})
        return root

    def test_01_real_narrative_and_evidence(self):
        brief = editorial.analyze_episode(self.episode())
        self.assertEqual(len(brief["fields"]), 12)
        self.assertIn("residuo de atención", brief["fields"]["central_thesis"]["value"])
        self.assertIn("treinta segundos", brief["fields"]["main_conflict"]["value"])
        self.assertTrue(brief["narrative_relations"])
        evidence_ids = {e["id"] for e in brief["evidence"]}
        for field in brief["fields"].values():
            self.assertTrue(set(field["evidence_ids"]) <= evidence_ids)
            if field["value"]: self.assertTrue(field["evidence_ids"])

    def test_02_unknown_does_not_invent(self):
        brief = editorial.analyze_episode(script={"blocks": [{"narracion_exacta": "La mesa es azul."}]})
        self.assertIsNone(brief["fields"]["promised_transformation"]["value"])
        self.assertIsNone(brief["fields"]["central_thesis"]["value"])
        self.assertFalse(brief["narrative_relations"])

    def test_03_causal_direction_negation_and_quantities(self):
        brief = editorial.analyze_episode(script={"blocks": [{"beat_type": "explicacion", "narracion_exacta": "No cura la ansiedad. Ese chequeo de treinta segundos te cuesta doce minutos."}]})
        for bad in ("CURA LA ANSIEDAD", "TE CUESTA 30 SEGUNDOS", "12 SEGUNDOS", "TE CURA EN 4 DÍAS"):
            self.assertFalse(alignment.evaluate_alignment("Concentración", bad, brief)["content_supported"], bad)
        self.assertTrue(alignment.evaluate_alignment("Concentración", "TE CUESTA 12 MINUTOS", brief)["content_supported"])
        self.assertEqual(brief["narrative_relations"][0]["type"], "mechanism")

    def test_04_reversed_same_words_blocked(self):
        brief = editorial.analyze_episode(script={"blocks": [{"narracion_exacta": "El miedo provoca evitación."}]})
        self.assertFalse(alignment.evaluate_alignment("Conducta", "EVITACIÓN PROVOCA MIEDO", brief)["content_supported"])
        negated = editorial.analyze_episode(script={"blocks": [{"narracion_exacta": "No es cierto que el celular causa ansiedad."}]})
        self.assertFalse(alignment.evaluate_alignment("Conducta", "CELULAR CAUSA ANSIEDAD", negated)["content_supported"])

    def test_05_cost_comparator_not_exact_quantity(self):
        quote = "Y esa salida te cuesta mucho más que treinta segundos."
        brief = editorial.analyze_episode(script={"blocks": [{"narracion_exacta": quote}]})
        result = alignment.evaluate_alignment("Foco", "TE CUESTA 30 SEGUNDOS", brief, source={"type": "template_cost_number", "evidence": quote})
        self.assertFalse(result["content_supported"])

    def test_06_complementarity_and_title_risk(self):
        b = editorial.analyze_episode(self.episode())
        good = alignment.evaluate_alignment(b["title"], "LA EXCUSA DE 30 SEGUNDOS", b)
        self.assertTrue(good["complementary"])
        self.assertTrue(alignment.evaluate_alignment("LA EXCUSA DE 30 SEGUNDOS", "LA EXCUSA DE 30 SEGUNDOS", b)["unnecessary_repetition"])
        self.assertTrue(alignment.evaluate_alignment("Cura garantizada en 99 días", "LA EXCUSA DE 30 SEGUNDOS", b)["title_claims_require_review"])

    def test_07_three_topics_ten_concepts_diversity(self):
        for index in range(3):
            result = cd.generate_copy_proposals(str(self.episode(index)))
            self.assertGreaterEqual(result["candidates_generated"], 10)
            self.assertEqual(len({s["approach"] for s in result["selected"]}), 3)
            self.assertTrue(result["editorial_intelligence"]["distinct_content_ideas"])
            for item in result["selected"]:
                self.assertTrue(item["promise_alignment"]["content_supported"])

    def test_08_rubric_is_not_ctr(self):
        result = cd.generate_copy_proposals(str(self.episode()))
        for item in result["selected"]:
            score = item["click_potential"]
            self.assertEqual(sum(score["weights"].values()), 75)
            self.assertEqual(score["alignment_checklist_score_0_75"], score["heuristic_score_0_100"])
            self.assertLessEqual(score["heuristic_score_0_100"], 75)
            self.assertIsNone(score["ctr_prediction"])
            self.assertEqual(sum(score["dimensions"].values()), score["heuristic_score_0_100"])
            self.assertIsNone(score["experimental_prediction"])
            self.assertIsNone(score["youtube_analytics_results"])

    def test_09_no_episode_contamination(self):
        first = cd.generate_copy_proposals(str(self.episode(0)))
        cd.generate_copy_proposals(str(self.episode(1)))
        again = cd.generate_copy_proposals(str(self.episode(0)))
        self.assertEqual(first["selected"], again["selected"])
        self.assertNotEqual(first["editorial_intelligence"]["brief"]["script_sha256"], cd.generate_copy_proposals(str(self.episode(1)))["editorial_intelligence"]["brief"]["script_sha256"])

    def test_10_audience_hypotheses_and_local_comments(self):
        b = editorial.analyze_episode(self.episode())
        path = self.root / "comments.json"
        editorial.write_artifact(path, [{"text": "¿Cómo estudio sin mirar el teléfono?", "author": "PRIVATE"}])
        result = audience.analyze_audience(b, analytics_path=self.root / "absent.json", comments_path=path)
        self.assertIn("hypotheses", result["preference_status"])
        self.assertNotIn("PRIVATE", json.dumps(result))
        self.assertEqual(result["applied_score_adjustment"], 0)

    def test_11_semantic_typographic_integration(self):
        result = engine.generate_thumbnail_concepts(str(self.episode(1)), record_copy_registry=False)
        for variant in result["variantes"]:
            self.assertTrue(variant["editorial_art_handoff"]["canonical_identity_locked"])
            self.assertEqual(variant["copy_typography_directive"]["editorial_promise"]["dominant_text"], variant["texto_opcional"])
            self.assertTrue(result["semantic_art_direction"]["slot_directions"][variant["id"]]["editorial_promise"])

    def test_12_legacy_mode_still_available(self):
        result = cd.generate_copy_proposals(str(self.episode()), editorial=False)
        self.assertEqual(len(result["selected"]), 3)
        self.assertNotIn("editorial_intelligence", result)

    def test_13_versioned_history_preserves_decisions(self):
        root = self.episode()
        result = cd.generate_copy_proposals(str(root), record=True)
        cd.record_decision(root.name, "M1", "approved", registry_path=str(self.registry))
        cd.generate_copy_proposals(str(root), record=True, title_override="Un plan nocturno frente al esfuerzo de mañana")
        ep = editorial.read_json(self.registry)["episodes"][root.name]
        self.assertEqual(len(ep["decisions"]), 1)
        self.assertGreaterEqual(len(ep["editorial_history"]), 2)
        self.assertTrue(list((self.registry.parent / ".editorial_backups").iterdir()))
        self.assertEqual(ep["real_results"], [])

    def measurement(self):
        return {"video_id": "test", "variant_id": "M1", "impressions": 2000, "ctr": .04,
                "views": 90, "initial_retention": None, "average_view_duration": 92,
                "traffic_source": "browse", "title": "Título usado", "thumbnail_sha256": "a"*64,
                "psychological_concept": "CURIOSIDAD", "visual_style": "ink", "published_at": "2026-01-01T00:00:00+00:00",
                "window_start": "2026-01-01T00:00:00+00:00", "window_end": "2026-01-08T00:00:00+00:00",
                "source": "youtube_analytics", "cohort": "focus_long_4min", "audience_segment": "returning"}

    def test_14_measurement_idempotency_independent_videos(self):
        root = self.episode(); cd.generate_copy_proposals(str(root), record=True)
        m = self.measurement()
        for count in range(10):
            audience.record_measurement(root.name, dict(m, views=90+count), str(self.registry))
        audience.record_measurement(root.name, m, str(self.registry))
        summary = audience.compare_measurements(str(self.registry), min_videos=1, min_impressions=1)
        self.assertEqual(summary["minimum_videos_per_arm"], 8)
        self.assertEqual(summary["minimum_impressions_per_video"], 1000)
        self.assertFalse(summary["comparisons"][0]["sample_sufficient"])
        self.assertEqual(summary["comparisons"][0]["arms"]["CURIOSIDAD"]["independent_videos"], 1)
        self.assertEqual(summary["automatic_weight_changes"], {})
        self.assertEqual(len(editorial.read_json(self.registry)["episodes"][root.name]["editorial_measurements"]), 10)

    def test_15_invalid_metrics_and_missing_context(self):
        root = self.episode(); cd.generate_copy_proposals(str(root), record=True)
        for key, value in (("ctr", 4), ("impressions", -1), ("views", float("nan")), ("source", "prediction")):
            with self.assertRaises(ValueError): audience.record_measurement(root.name, dict(self.measurement(), **{key: value}), str(self.registry))
        audience.record_measurement(root.name, dict(self.measurement(), audience_segment=None), str(self.registry))
        self.assertFalse(audience.compare_measurements(str(self.registry))["comparisons"])

    def test_16_offline_execution(self):
        with patch("socket.socket", side_effect=AssertionError("Network forbidden")):
            cd.generate_copy_proposals(str(self.episode()))

    def test_17_final_thumbnail_never_overwritten(self):
        root = self.episode(); final = root / "miniatura_final.png"
        final.write_bytes(b"approved-final-do-not-touch")
        old = final.read_bytes()
        # Use the real orchestration; rendering mocked here because typography is
        # covered by dedicated integration tests and the generated gallery.
        def render(concept, path):
            Path(path).write_bytes(b"new-preview")
            return {"width": 1280, "height": 720, "format": "PNG", "size_bytes": 11, "source_engine": "test"}
        with patch.object(engine, "render_local_concept_preview_png", side_effect=render), patch.object(engine, "build_mobile_legibility_sheet", return_value="sheet.png"), patch.object(engine, "evaluate_thumbnail_suite", return_value={"variants": []}):
            engine.generate_local_thumbnail_suite_f13(str(root))
        self.assertEqual(final.read_bytes(), old)

    def test_18_real_reference_protection(self):
        refs = engine.get_canonical_references_map()
        before = {k: v.get("sha256") for k, v in refs.items()}
        engine.generate_thumbnail_concepts(str(self.episode()), record_copy_registry=False)
        self.assertEqual(before, {k: v.get("sha256") for k, v in engine.get_canonical_references_map().items()})

    def test_19_learning_small_sample_cannot_activate(self):
        with self.assertRaises(ValueError):
            audience.review_learning(["focus"], "CURIOSIDAD", 2, note="revisión", registry_path=str(self.registry))

    def test_20_learning_activation_and_reversal_audit(self):
        root = self.episode(); cd.generate_copy_proposals(str(root), record=True)
        for arm in ("CURIOSIDAD", "CONTRASTE"):
            for i in range(8):
                audience.record_measurement(root.name, dict(self.measurement(), video_id=f"{arm}-{i}", psychological_concept=arm), str(self.registry))
        group = audience.compare_measurements(str(self.registry))["comparisons"][0]
        self.assertTrue(group["sample_sufficient"])
        event = audience.review_learning(group["cohort"], "CURIOSIDAD", 1, note="Asociación revisada, no causal", registry_path=str(self.registry))
        self.assertEqual(audience.reviewed_priors(group["cohort"], str(self.registry)), {"CURIOSIDAD": 1})
        self.assertEqual(audience.reviewed_priors(["otra"], str(self.registry)), {})
        audience.revoke_learning(event["event_id"], note="Retirar ensayo", registry_path=str(self.registry))
        self.assertEqual(audience.reviewed_priors(group["cohort"], str(self.registry)), {})
        doc = editorial.read_json(self.registry)
        self.assertEqual(len(doc["editorial_learning_events"]), 2)
        self.assertEqual(len(doc["episodes"][root.name]["editorial_measurements"]), 16)


if __name__ == "__main__":
    unittest.main()
