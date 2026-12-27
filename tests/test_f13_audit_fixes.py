"""Verification tests for Fábrica 13 root-cause audit fixes.

Zero network calls, zero API spend, zero external side effects outside temp dirs.
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import wave

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"
for _p in (str(REPO_ROOT), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import f13_craft_qa
import f13_tool
import media_tools


def _write_speech_like_wav(path: pathlib.Path, duration_sec: float = 6.0, sr: int = 48000) -> None:
    """Create a 48 kHz stereo PCM16 WAV with speech bursts and a clean 1.5s pause."""
    path.parent.mkdir(parents=True, exist_ok=True)
    n = int(round(duration_sec * sr))
    buf = bytearray()
    for i in range(n):
        t = i / float(sr)
        # Active speech on [0.2..2.2] and [3.8..5.6], quiet pause on [2.2..3.8]
        active = (0.2 <= t <= 2.2) or (3.8 <= t <= 5.6)
        amp = 0.28 * (0.7 + 0.3 * math.sin(2.0 * math.pi * 4.5 * t)) if active else 0.0
        sample = int(max(-32767, min(32767, amp * 32767.0 * (0.6 * math.sin(2 * math.pi * 190 * t) + 0.4 * math.sin(2 * math.pi * 380 * t)))))
        buf.extend(struct.pack("<hh", sample, sample))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(buf))


class TestF13AuditFixes(unittest.TestCase):
    def test_01_f13_craft_js_deterministic_and_valid_syntax(self) -> None:
        craft_path = REPO_ROOT / "assets" / "f13_kit" / "f13_craft.js"
        self.assertTrue(craft_path.is_file())
        code = craft_path.read_text(encoding="utf-8")
        # Determinism invariants (strip comments first)
        code_no_comments = "\n".join(
            line for line in code.splitlines() if not line.strip().startswith(("*", "/*", "//"))
        )
        for forbidden in ("Math.random(", "Date.now(", "fetch("):
            self.assertNotIn(forbidden, code_no_comments)

        bun = shutil.which("bun") or str(pathlib.Path.home() / ".bun" / "bin" / "bun.exe")
        probe = (
            f'require({json.dumps(str(craft_path))});'
            'const F = globalThis.F13Craft;'
            'if (!F || typeof F.drawCharacter !== "function" || typeof F.createStage3D !== "function" || typeof F.drawFlowLayer !== "function") process.exit(2);'
            'const tr = F.monotoneTrack([{t:0, z:1, x:0}, {t:2, z:1.2, x:100}]);'
            'const mid = tr(1);'
            'if (!(mid.z > 1.0 && mid.z < 1.2 && Math.abs(mid.x - 50) < 1e-6)) process.exit(3);'
            'const st = F.createStage3D({eye:[0,3,10], lookAt:[0,1,0]});'
            'const pt = st.project([0,1,0]);'
            'if (!Number.isFinite(pt[0]) || !Number.isFinite(pt[1])) process.exit(4);'
            'const r1 = F.mulberry32(42)(), r2 = F.mulberry32(42)();'
            'if (r1 !== r2) process.exit(5);'
            'console.log("OK_CRAFT");'
        )
        proc = subprocess.run([bun, "-e", probe], capture_output=True, text=True, timeout=20)
        self.assertEqual(proc.returncode, 0, msg=proc.stderr or proc.stdout)
        self.assertIn("OK_CRAFT", proc.stdout)

    def test_02_resource_catalog_exposes_demos_libs_registry_and_remotion(self) -> None:
        demos = f13_tool.cmd_catalog(argparse.Namespace(kind="demos", query="", verified_only=False, runnable_only=True, limit=60))
        self.assertTrue(demos["ok"])
        self.assertGreaterEqual(demos["lemo_demos_count"], 3)
        self.assertTrue(all(d["demo_entry"].endswith("index.html") for d in demos["lemo_demos"]))

        styles = f13_tool.cmd_catalog(argparse.Namespace(kind="styles", query="", verified_only=False, runnable_only=False, limit=120))
        self.assertTrue(styles["ok"])
        self.assertGreaterEqual(styles["count"], 95)
        self.assertEqual(styles["runnable_demos_count"], demos["lemo_demos_count"])

        libs = f13_tool.cmd_catalog(argparse.Namespace(kind="libs", query="", verified_only=False, runnable_only=False, limit=40))
        self.assertTrue(libs["ok"])
        by_key = {it["key"]: it for it in libs["items"]}
        for req_key in ("craft", "motion", "cinema", "gsap", "three", "matter", "rough", "d3", "p5", "lemo-core", "f13_raster"):
            self.assertIn(req_key, by_key)
            self.assertTrue(by_key[req_key]["available"], f"Missing local lib: {req_key}")

        res = f13_tool.cmd_catalog(argparse.Namespace(kind="resources", query="three", verified_only=False, runnable_only=False, limit=20))
        self.assertTrue(res["ok"])
        self.assertTrue(any(l["key"] == "three" for l in res["libs"]))

        comps = f13_tool.cmd_catalog(argparse.Namespace(kind="components", query="Kinetic", verified_only=False, runnable_only=False, limit=20))
        self.assertTrue(comps["ok"])
        self.assertGreater(comps["remotion_tsx_count"], 0)

    def test_03_plan_validation_subagent_brief_and_continuous_scaffold(self) -> None:
        tmp_parent = REPO_ROOT / "work" / "_test_audit_fixes"
        tmp_parent.mkdir(parents=True, exist_ok=True)
        ep_dir = pathlib.Path(tempfile.mkdtemp(prefix="ep_", dir=str(tmp_parent)))
        try:
            init = f13_tool.cmd_init_episode(argparse.Namespace(
                slug="test_cont", title="Prueba Continua", duration_min=2.0, mode="continuous", dir=str(ep_dir),
            ))
            self.assertTrue(init["ok"])

            # Empty draft plan MUST fail validate-plan
            v_empty = f13_tool.cmd_validate_plan(argparse.Namespace(episode=str(ep_dir)))
            self.assertFalse(v_empty["ok"])
            self.assertGreaterEqual(len(v_empty["blocking_issues"]), 2)

            # Populate real art_bible + continuous storyboard (including a flat-plate warning test)
            (ep_dir / "art_bible.json").write_text(json.dumps({
                "schema_version": 3,
                "status": "approved",
                "title": "Prueba Continua",
                "composition_mode": "continuous",
                "visual_world": "Estudio nocturno cálido con papel editorial",
                "palette": {"bg": "#0C1018", "accent": "#00F5D4", "warm": "#FFB84D"},
                "typography": {"display": "Space Grotesk", "body": "Inter"},
                "materials": {"paper": "grano cálido", "wood": "nogal"},
                "lighting": {"key": "ámbar lateral", "rim": "menta"},
                "characters": [{"id": "EL_HOY", "role": "protagonista"}],
                "flow_layering_strategy": "Separar fondo y props para animar con F13Craft.drawFlowLayer",
            }, ensure_ascii=False, indent=2), encoding="utf-8")

            (ep_dir / "storyboard.json").write_text(json.dumps({
                "schema_version": 2,
                "status": "approved",
                "title": "Prueba Continua",
                "composition_mode": "continuous",
                "hook_strategy": "character_conflict",
                "promise_alignment": "Abre in media res en el dilema de la miniatura",
                "scenes": [
                    {
                        "id": "s01_gancho",
                        "start_sec": 0.0,
                        "end_sec": 8.0,
                        "action": "EL_HOY reacciona al reloj mientras la torre cede",
                        "layering_mode": "layered_assets",
                        "tools": ["F13Craft", "rough"],
                        "framing": "plano medio → acercamiento",
                    },
                    {
                        "id": "s02_mecanismo",
                        "start_sec": 8.0,
                        "end_sec": 18.0,
                        "action": "Escenario 2.5D muestra bloques cayendo",
                        "layering_mode": "procedural_2d",
                        "tools": ["F13Craft", "three"],
                        "framing": "plano general en perspectiva",
                    },
                ],
            }, ensure_ascii=False, indent=2), encoding="utf-8")

            # Add multi-chapter episode_words.json to prove continuous scaffold consumes ALL voice blocks
            (ep_dir / "audio" / "episode_words.json").write_text(json.dumps({
                "total_duration_sec": 17.0,
                "chapters": [{"chapter_id": "ch01", "duration_sec": 8.0}, {"chapter_id": "ch02", "duration_sec": 9.0}],
                "words": [
                    {"text": "Hola", "episode_start_sec": 0.1, "episode_end_sec": 0.5},
                    {"text": "mundo.", "episode_start_sec": 0.6, "episode_end_sec": 1.1},
                    {"text": "Segunda", "episode_start_sec": 9.0, "episode_end_sec": 9.5},
                    {"text": "parte.", "episode_start_sec": 9.6, "episode_end_sec": 10.2},
                ],
                "subtitles": [
                    {"text": "Hola mundo.", "start_sec": 0.1, "end_sec": 1.1},
                    {"text": "Segunda parte.", "start_sec": 9.0, "end_sec": 10.2},
                ],
            }, ensure_ascii=False), encoding="utf-8")

            v_ok = f13_tool.cmd_validate_plan(argparse.Namespace(episode=str(ep_dir)))
            self.assertTrue(v_ok["ok"], msg=v_ok)
            self.assertEqual(v_ok["composition_mode"], "continuous")
            self.assertEqual(v_ok["scenes_count"], 2)

            brief = f13_tool.cmd_plan_brief(argparse.Namespace(episode=str(ep_dir), chapter="", scenes="s01_gancho", no_md=False))
            self.assertTrue(brief["ok"])
            self.assertEqual(len(brief["scenes"]), 1)
            self.assertTrue(pathlib.Path(brief["markdown_file"]).is_file())

            # Scaffold continuous modular composition with --lib rough --lib three
            scaf = f13_tool.cmd_scaffold_composition(argparse.Namespace(
                episode=str(ep_dir), name="main", no_craft=False, gsap_plugin=["SplitText"],
                lib=["rough", "three"], tail_pad=0.5, force=True,
            ))
            self.assertTrue(scaf["ok"])
            self.assertEqual(scaf["composition_mode"], "continuous")
            ch_res = scaf["chapters"][0]
            self.assertEqual(ch_res["subtitle_cues"], 2)
            self.assertIn("scenes/s01_gancho.js", ch_res["scene_modules"])
            self.assertIn("scenes/s02_mecanismo.js", ch_res["scene_modules"])
            main_dir = ep_dir / "compositions" / "main"
            self.assertTrue((main_dir / "assets" / "f13_craft.js").is_file())
            self.assertTrue((main_dir / "assets" / "plan_context.js").is_file())
            self.assertTrue((main_dir / "assets" / "libs" / "rough.js").is_file())
            self.assertTrue((main_dir / "assets" / "libs" / "three.module.js").is_file())
            self.assertTrue((main_dir / "assets" / "SplitText.min.js").is_file())
            html_txt = (main_dir / "index.html").read_text(encoding="utf-8")
            self.assertIn("f13_craft.js", html_txt)
            self.assertIn("plan_context.js", html_txt)
            self.assertIn("scenes/s01_gancho.js", html_txt)
            self.assertIn("assets/libs/rough.js", html_txt)
        finally:
            shutil.rmtree(ep_dir, ignore_errors=True)

    def test_04_mix_audio_detects_inaudible_music_and_auto_calibrates(self) -> None:
        tmp_parent = REPO_ROOT / "work" / "_test_audit_fixes"
        tmp_parent.mkdir(parents=True, exist_ok=True)
        ep_dir = pathlib.Path(tempfile.mkdtemp(prefix="mix_", dir=str(tmp_parent)))
        try:
            f13_tool.cmd_init_episode(argparse.Namespace(
                slug="test_mix", title="Test Mix", duration_min=0.2, mode="continuous", dir=str(ep_dir),
            ))
            _write_speech_like_wav(ep_dir / "audio" / "ch01_voice.wav", duration_sec=6.0)
            (ep_dir / "audio" / "episode_words.json").write_text(json.dumps({
                "chapters": [{"chapter_id": "ch01", "duration_sec": 6.0}],
            }), encoding="utf-8")

            # Case A: Reproduce the proven -18.5 dB bug on quiet f13p312_introspeccion.wav -> MUST detect inaudible_music_risk!
            plan_bad = ep_dir / "plan_bad.json"
            plan_bad.write_text(json.dumps({
                "schema_version": 1,
                "music_enabled": True,
                "music_tracks": [
                    {"asset": "music_acts/f13p312_introspeccion.wav", "at_sec": 0.0, "duration_sec": 6.0, "gain_db": -18.5}
                ],
                "sfx_events": [],
            }), encoding="utf-8")
            res_bad = f13_tool.cmd_mix_audio(argparse.Namespace(episode=str(ep_dir), plan=str(plan_bad), target_duration=6.0))
            ma_bad = res_bad["music_audibility"]
            self.assertTrue(ma_bad["measured"])
            self.assertTrue(ma_bad["inaudible_music_risk"], msg=f"Expected inaudible risk, got: {ma_bad}")
            self.assertGreater(ma_bad["recommended_gain_delta_db"], 5.0)
            self.assertFalse(res_bad["music_audible"])

            # Case B: Omit gain_db ("auto") -> MUST auto-calibrate so music is clearly audible without masking!
            plan_auto = ep_dir / "plan_auto.json"
            plan_auto.write_text(json.dumps({
                "schema_version": 1,
                "music_enabled": True,
                "music_tracks": [
                    {"asset": "music_acts/f13p312_introspeccion.wav", "at_sec": 0.0, "duration_sec": 6.0}
                ],
                "sfx_events": [],
            }), encoding="utf-8")
            res_auto = f13_tool.cmd_mix_audio(argparse.Namespace(episode=str(ep_dir), plan=str(plan_auto), target_duration=6.0))
            ma_auto = res_auto["music_audibility"]
            self.assertTrue(ma_auto["measured"])
            self.assertTrue(res_auto["music_tracks"][0]["auto_calibrated"])
            self.assertFalse(ma_auto["inaudible_music_risk"], msg=f"Auto-calibrated music still inaudible: {ma_auto}")
            self.assertFalse(ma_auto["masking_music_risk"], msg=f"Auto-calibrated music masking voice: {ma_auto}")
            self.assertTrue(res_auto["music_audible"])
        finally:
            shutil.rmtree(ep_dir, ignore_errors=True)

    def test_05_temporal_stillness_and_drawmediashot_overuse_detection(self) -> None:
        tmp_parent = REPO_ROOT / "work" / "_test_audit_fixes"
        tmp_parent.mkdir(parents=True, exist_ok=True)
        ep_dir = pathlib.Path(tempfile.mkdtemp(prefix="qa_", dir=str(tmp_parent)))
        try:
            # Create a 5s completely frozen color video via FFmpeg to verify stillness detection
            still_mp4 = ep_dir / "still.mp4"
            media_tools.run_ffmpeg([
                "-y", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=10:duration=5",
                "-vf", "loop=-1:size=1:start=0,trim=duration=5,setpts=PTS-STARTPTS",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", str(still_mp4),
            ])
            m_unint = f13_craft_qa.analyze_video_motion_and_continuity(
                still_mp4, media_tools.ffmpeg_executable(), sample_fps=2.0, still_min_sec=3.0,
            )
            self.assertTrue(m_unint["ok"])
            self.assertGreaterEqual(m_unint["unintentional_stillness_count"], 1)

            # Same video with storyboard marking intentional_still=True -> 0 unintentional stillness!
            m_int = f13_craft_qa.analyze_video_motion_and_continuity(
                still_mp4, media_tools.ffmpeg_executable(), sample_fps=2.0, still_min_sec=3.0,
                storyboard_scenes=[{"id": "s1", "start_sec": 0.0, "end_sec": 5.0, "intentional_still": True}],
            )
            self.assertEqual(m_int["unintentional_stillness_count"], 0)

            # Verify drawMediaShot overuse detection in storyboard-to-code alignment
            comp = ep_dir / "compositions" / "ch01"
            comp.mkdir(parents=True, exist_ok=True)
            (comp / "film.js").write_text(
                "C.drawMediaShot(ctx, a, {}); C.drawMediaShot(ctx, b, {}); C.drawMediaShot(ctx, c, {});\n",
                encoding="utf-8",
            )
            align = f13_craft_qa.check_storyboard_composition_alignment(ep_dir)
            self.assertTrue(align["draw_media_overuse_risk"])
            self.assertEqual(align["draw_media_shot_calls"], 3)
        finally:
            shutil.rmtree(ep_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
