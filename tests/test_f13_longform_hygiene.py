"""Checks only synthetic, isolated plans and still images."""
import json

from PIL import Image

from scripts import f13_craft_qa as qa
import thumbnail_engine_f13 as engine


def test_longform_only_and_opening(_f13_auto_isolate_state):
    tmp_path = _f13_auto_isolate_state["root"]
    scenes = [
        dict(id=f"s{i}", chapter_id="ch01", start_sec=i * 7, tools=["Canvas 2D"],
             action="reloj", initial_state="cerrado", final_state="cerrado")
        for i in range(4)
    ]
    story = dict(duration_sec=479, scenes=scenes, hook_strategy="in_media_res")

    def warnings():
        (tmp_path / "storyboard.json").write_text(json.dumps(story), encoding="utf-8")
        return " ".join(qa.validate_episode_plan(tmp_path)["warnings"])

    assert "WARN" not in warnings()
    story["duration_sec"] = 480
    report = warnings()
    assert "Casting" in report and "0/4" in report and "Clichés" in report
    for scene, family in zip(scenes, ["Three.js", "Matter.js", "DrawSVG", "MorphSVG"]):
        scene.update(tech_family=family, final_state="abierto", intentional_callback=True)
    assert "WARN" not in warnings()
    story["duration_sec"] = 10
    for i, scene in enumerate(scenes, 1):
        scene.update(chapter_id=f"ch0{i}", tools=[], tech_family="inventada")
    assert "tools" in warnings()


def test_sfx_thresholds_and_motifs():
    def cues(n, total, motif=False):
        return [{"asset": "a.wav", "motif": motif}] * n + [
            {"asset": f"{i}.wav"} for i in range(total - n)
        ]

    assert not qa.sfx_diversity(cues(9, 9))["warnings"]
    assert not qa.sfx_diversity(cues(3, 12))["warnings"]
    assert not qa.sfx_diversity(cues(4, 16, True))["warnings"]
    assert qa.sfx_diversity(cues(4, 16))["warnings"]
    result = qa.sfx_diversity(cues(3, 10))
    assert result["warnings"] and result["unique_sfx_assets"] == 8
    assert result["max_asset_share"] == 0.3 and result["repeated_assets"] == {"a.wav": 3}


def test_qa_surfaces_old_mix_repetition(_f13_auto_isolate_state):
    tmp_path = _f13_auto_isolate_state["root"]
    out = tmp_path / "output"
    out.mkdir()
    (out / "audio_mix_report.json").write_text(json.dumps({"sfx_events": [{"asset": "a"}] * 10}))
    report = qa.run_episode_qa(tmp_path, "")
    assert report["audio_check"]["sfx_diversity"]["max_asset_share"] == 1
    assert any(f["severity"] == "perceptible" and "SFX repetido" in f["detail"]
               for f in report["findings"])


def test_stamp_and_nonblocking_alerts(_f13_auto_isolate_state):
    tmp_path = _f13_auto_isolate_state["root"]
    path = tmp_path / "flat.png"
    Image.new("RGB", (1280, 720), "#112233").save(path)
    box = [100, 520, 410, 613]
    concept = {"texto_opcional": "OTRO DÍA", "typography_res": {"render_telemetry": {"text_boxes": [box]}}}
    report = engine.evaluate_thumbnail_variant(concept, {}, str(path))
    assert report["pixel_metrics"]["flat_background_warning"]
    assert report["pixel_metrics"]["mobile_bottom_warning"]
    assert report["technical_hygiene"]["passed"]
    box[-1] = 612
    Image.linear_gradient("L").resize((1280, 720)).save(path)
    metrics = engine.evaluate_thumbnail_variant(concept, {}, str(path))["pixel_metrics"]
    assert not metrics["flat_background_warning"] and not metrics["mobile_bottom_warning"]
    sheet = engine.build_mobile_legibility_sheet([{"png_file": path.name}], str(tmp_path))
    with Image.open(tmp_path / sheet) as preview:
        assert preview.crop((1260, 190, 1380, 258)).getextrema()[0][1] > 230
