"""Offline structural tests for Gemini 3.8 multipart TTS in Fábrica 13.

Zero external network requests, zero Gemini API calls, zero spend.
Uses Python stdlib unittest so no extra packages are required.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import math
import pathlib
import shutil
import struct
import sys
import tempfile
import unittest
from unittest import mock
import wave

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"
TESTS_DIR = REPO_ROOT / "tests"
for _p in (str(REPO_ROOT), str(SCRIPTS_DIR), str(TESTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import f13_free_voice
import f13_retry_policy
from f13_test_isolation import isolated_f13_environment
import f13_tool


def _make_synthetic_wav_bytes(duration_sec: float = 2.0, sample_rate: int = 24000) -> bytes:
    """Create a valid 24 kHz mono PCM16 WAV with gentle modulated tone bursts (non-silent)."""
    n_frames = int(round(duration_sec * sample_rate))
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        samples = bytearray()
        for i in range(n_frames):
            t = i / float(sample_rate)
            env = 0.35 if (t % 0.45) < 0.32 else 0.002
            val = int(max(-32767, min(32767, env * 20000.0 * math.sin(2.0 * math.pi * 210.0 * t))))
            samples.extend(struct.pack("<h", val))
        wf.writeframes(bytes(samples))
    return buf.getvalue()


def _make_fake_interactions_response(wav_bytes: bytes, status_code: int = 200):
    b64 = base64.b64encode(wav_bytes).decode("ascii")
    body = {
        "id": "int_test_001",
        "status": "completed",
        "steps": [
            {
                "type": "model_output",
                "content": [
                    {"type": "audio", "mime_type": "audio/wav", "data": b64},
                ],
            }
        ],
    }

    class _FakeResp:
        def __init__(self):
            self.status_code = status_code
            self.headers = {}
            self.text = json.dumps(body)

        def json(self):
            return body

    return _FakeResp()


def _make_norm_item(
    idx: int,
    text: str,
    *,
    voice: str = "Charon",
    speaker: str = "Narrador",
    group: str = "",
    pause_before: float = 0.0,
    pause_after: float = 0.18,
    style: str = "Base vocal rioplatense sobria.",
    delivery: str = "Tono claro y cercano.",
):
    toks = f13_tool._spoken_tokens(text)
    return {
        "orig_idx": idx,
        "line_id": f"ch01_{idx + 1:02d}",
        "frag": {"text": text},
        "text": text,
        "spoken_text": " ".join(toks),
        "spoken_tokens": toks,
        "word_count": len(toks),
        "text_chars": len(text),
        "payload_chars": len(text) + len(style) + len(delivery),
        "rate": "+0%",
        "pitch": "+0Hz",
        "volume": "+0%",
        "pause_before": pause_before,
        "pause_after": pause_after,
        "voice": voice,
        "speaker": speaker,
        "group": group,
        "frag_speed": 1.0,
        "style": style,
        "delivery": delivery,
        "preserve_exact": True,
        "ext_path": None,
        "legacy_ident": {},
    }


def _fake_align_words(wav_path, text, aligner="auto", whisper_model="base", language="es", fallback_tag="gemini_speech_interval_aligned"):
    toks = [t for t in str(text or "").split() if t]
    dur = float(f13_tool._wav_duration_fast(wav_path) or 2.0)
    if not toks:
        return [], fallback_tag
    step = max(0.03, dur / float(len(toks)))
    words = []
    for i, tok in enumerate(toks):
        st = round(min(dur - 0.03, i * step), 3)
        en = round(min(dur, st + max(0.03, step * 0.85)), 3)
        words.append({"text": tok, "start_sec": st, "end_sec": en})
    return words, "faster_whisper_base"


def _fake_run_ffmpeg(arguments, cwd=None, timeout=None):
    """Pure-Python 48 kHz stereo WAV writer for isolated unit tests without spawning child processes."""
    out_path = pathlib.Path(arguments[-1])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    # Create a valid 2.0s 48 kHz stereo PCM16 WAV (fast, silent-safe)
    n_frames = 48000 * 2
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(48000)
        wf.writeframes(b"\x00\x00\x00\x00" * n_frames)


class TestGeminiMultipartTTS(unittest.TestCase):
    def test_build_interactions_payload_single_speaker_multipart(self):
        base = "Español rioplatense natural, voz serena y cercana."
        parts = [
            {"text": "Día uno: sentís que encontraste algo increíble.", "delivery": "Entusiasmo contenido y ágil."},
            {"text": "Día cuatro: lo mirás... <short pause> y pesa como plomo.", "delivery": "Baja energía y peso sutil."},
            {"text": "Pero no te falta disciplina.", "delivery": "Firme, claro y empático."},
        ]
        payload, summary = f13_free_voice.build_interactions_payload(
            f13_free_voice.MODEL,
            voice="Charon",
            style=base,
            parts=parts,
        )
        self.assertEqual(payload["model"], "gemini-3.8-flash-tts")
        self.assertIs(payload["store"], False)
        self.assertEqual(payload["response_format"], {"type": "audio"})
        self.assertEqual(payload["generation_config"]["speech_config"], [{"voice": "Charon"}])

        content = payload["input"][0]["content"]
        self.assertEqual(len(content), 3)
        self.assertEqual(content[0]["text"], parts[0]["text"])
        self.assertEqual(content[1]["text"], parts[1]["text"])
        for idx, item in enumerate(content):
            self.assertEqual(item["type"], "text")
            ann = item["annotations"][0]
            self.assertEqual(ann["type"], "speech_metadata")
            self.assertNotIn("speaker", ann)
            self.assertIn(base, ann["style"])
            self.assertIn(parts[idx]["delivery"], ann["style"])
            self.assertEqual(ann["style"].count(base), 1)

        self.assertTrue(summary["multipart"])
        self.assertEqual(summary["parts_count"], 3)
        self.assertFalse(summary["multi_speaker"])

    def test_build_interactions_payload_multi_speaker_and_collapse(self):
        cast = [
            {"speaker": "EL_AHORA", "voice": "Puck", "style_prompt": "Voz ágil e impulsiva."},
            {"speaker": "EL_MANANA", "voice": "Charon", "style_prompt": "Voz serena y profunda."},
        ]
        parts = [
            {"speaker": "EL_AHORA", "text": "Hagámoslo mañana, hoy estoy cansado.", "delivery": "Excusa rápida y ligera."},
            {"speaker": "EL_MANANA", "text": "Eso mismo dijiste el martes pasado.", "delivery": "Calma firme y directa."},
        ]
        payload, summary = f13_free_voice.build_interactions_payload(
            f13_free_voice.MODEL,
            parts=parts,
            cast=cast,
        )
        self.assertEqual(
            payload["generation_config"]["speech_config"],
            {
                "speakers": [
                    {"speaker": "EL_AHORA", "voice": "Puck"},
                    {"speaker": "EL_MANANA", "voice": "Charon"},
                ]
            },
        )
        content = payload["input"][0]["content"]
        self.assertEqual(content[0]["annotations"][0]["speaker"], "EL_AHORA")
        self.assertEqual(content[1]["annotations"][0]["speaker"], "EL_MANANA")
        self.assertIn("Voz ágil", content[0]["annotations"][0]["style"])
        self.assertIn("Voz serena", content[1]["annotations"][0]["style"])
        self.assertTrue(summary["multi_speaker"])

        single_payload, single_summary = f13_free_voice.build_interactions_payload(
            f13_free_voice.MODEL,
            parts=[parts[0], {"speaker": "EL_AHORA", "text": "Solo cinco minutos más.", "delivery": "Rápido."}],
            cast=cast,
        )
        self.assertEqual(single_payload["generation_config"]["speech_config"], [{"voice": "Puck"}])
        self.assertNotIn("speaker", single_payload["input"][0]["content"][0]["annotations"][0])
        self.assertFalse(single_summary["multi_speaker"])

        with self.assertRaisesRegex(ValueError, "hasta 2 hablantes"):
            f13_free_voice.build_interactions_payload(
                f13_free_voice.MODEL,
                parts=[
                    {"speaker": "EL_AHORA", "voice": "Puck", "text": "Uno."},
                    {"speaker": "EL_HOY", "voice": "Orus", "text": "Dos."},
                    {"speaker": "EL_MANANA", "voice": "Charon", "text": "Tres."},
                ],
            )

    def test_multipart_batching_efficiency_and_constraints(self):
        vocab = ("cada", "día", "tu", "mente", "busca", "una", "nueva", "excusa", "para", "frenar")

        def _frags(count: int, words_each: int, **kwargs):
            return [
                _make_norm_item(i, " ".join(vocab[(i + w) % len(vocab)] for w in range(words_each)), **kwargs)
                for i in range(count)
            ]

        self.assertEqual(len(f13_tool._plan_gemini_multipart_batches(_frags(6, 20), multipart_enabled=True)), 1)
        # ~175 words (~70s) stays in 1 request (proves NO artificial 60s cutoff)
        self.assertEqual(len(f13_tool._plan_gemini_multipart_batches(_frags(5, 35), multipart_enabled=True)), 1)
        # 2 minutes (~280 words, 7 fragments) -> 2 requests
        self.assertEqual(len(f13_tool._plan_gemini_multipart_batches(_frags(7, 40), multipart_enabled=True)), 2)
        # 5 minutes (~750 words, 18 fragments) -> 4-5 requests
        b_5m = f13_tool._plan_gemini_multipart_batches(_frags(18, 42), multipart_enabled=True)
        self.assertGreaterEqual(len(b_5m), 4)
        self.assertLessEqual(len(b_5m), 5)
        # 10 minutes (~1500 words, 36 fragments) -> 8-10 requests
        b_10m = f13_tool._plan_gemini_multipart_batches(_frags(36, 42), multipart_enabled=True)
        self.assertGreaterEqual(len(b_10m), 8)
        self.assertLessEqual(len(b_10m), 10)
        # Explicit group (~320 words ≈ 128s) stays intact in 1 request
        self.assertEqual(
            len(f13_tool._plan_gemini_multipart_batches(_frags(8, 40, group="climax_continuo"), multipart_enabled=True)),
            1,
        )
        # 3 speakers auto-split so no batch exceeds 2 speakers
        tri_items = [
            _make_norm_item(0, "Línea de ahora.", voice="Puck", speaker="EL_AHORA"),
            _make_norm_item(1, "Línea de hoy.", voice="Orus", speaker="EL_HOY"),
            _make_norm_item(2, "Línea de mañana.", voice="Charon", speaker="EL_MANANA"),
            _make_norm_item(3, "Respuesta de mañana.", voice="Charon", speaker="EL_MANANA"),
        ]
        b_tri = f13_tool._plan_gemini_multipart_batches(tri_items, multipart_enabled=True)
        self.assertEqual(len(b_tri), 2)
        self.assertTrue(all(len({it["speaker"] for it in batch}) <= 2 for batch in b_tri))
        # Explicit dramatic silence (>= 1.0s) splits auto-grouped batches
        pause_items = [
            _make_norm_item(0, "Antes del silencio dramático.", pause_after=1.2),
            _make_norm_item(1, "Después del silencio dramático.", pause_after=0.18),
        ]
        self.assertEqual(len(f13_tool._plan_gemini_multipart_batches(pause_items, multipart_enabled=True)), 2)
        # Disabled multipart -> 1 fragment per batch
        self.assertEqual(len(f13_tool._plan_gemini_multipart_batches(_frags(5, 25), multipart_enabled=False)), 5)

    def test_strip_tts_inline_tags(self):
        raw = "Esperá... <short pause> ¿escuchaste eso? <sigh> No es pereza."
        self.assertEqual(f13_tool._strip_tts_inline_tags(raw), "Esperá... ¿escuchaste eso? No es pereza.")
        self.assertEqual(f13_tool._spoken_tokens(raw), ["Esperá...", "¿escuchaste", "eso?", "No", "es", "pereza."])

    def test_cmd_voice_multipart_offline_auth_cache_alignment_and_no_silent_fallback(self):
        with tempfile.TemporaryDirectory() as iso_tmp:
            iso_root = pathlib.Path(iso_tmp) / "_f13_iso"
            with isolated_f13_environment(iso_root):
                ep_dir = iso_root / "episode_mp_test"
                ep_dir.mkdir(parents=True, exist_ok=True)
                (ep_dir / "expediente.json").write_text(
                    json.dumps({"episode_id": ep_dir.name, "schema_version": 1}),
                    encoding="utf-8",
                )
                (ep_dir / "episode_state.json").write_text(
                    json.dumps({"episode_id": ep_dir.name, "schema_version": 1}),
                    encoding="utf-8",
                )
                vocab = ("cada", "día", "tu", "mente", "busca", "algo", "nuevo", "para", "seguir", "adelante")
                script_obj = {
                    "schema_version": 1,
                    "provider": "gemini-tts",
                    "voice": "Charon",
                    "model": "gemini-3.8-flash-tts",
                    "style_prompt": "Español rioplatense natural, sobrio y cercano.",
                    "aligner": "faster-whisper",
                    "chapters": [
                        {
                            "chapter_id": "ch01",
                            "fragments": [
                                {
                                    "line_id": f"ch01_{i + 1:02d}",
                                    "pause_before_ms": 150 if i == 0 else 0,
                                    "pause_after_ms": 400 if i == 6 else 180,
                                    "delivery": f"Matiz emocional número {i + 1}.",
                                    "text": (
                                        f"Bloque {i + 1} <short pause> "
                                        + " ".join(vocab[(i + k) % len(vocab)] for k in range(38))
                                        + "."
                                    ),
                                }
                                for i in range(7)
                            ],
                        }
                    ],
                }
                script_path = ep_dir / "voice_script.json"
                script_path.write_text(json.dumps(script_obj, ensure_ascii=False, indent=2), encoding="utf-8")

                captured_payloads = []
                fake_wav = _make_synthetic_wav_bytes(duration_sec=2.4)

                def _fake_post(url, headers=None, json=None, timeout=None, allow_redirects=False):
                    captured_payloads.append({"url": url, "payload": json, "timeout": timeout})
                    return _make_fake_interactions_response(fake_wav)

                args = argparse.Namespace(
                    episode=str(ep_dir),
                    script=str(script_path),
                    chapter="ch01",
                    provider="",
                    voice="",
                    model="",
                    aligner="faster-whisper",
                    whisper_model="base",
                    global_speed=None,
                    no_multipart=False,
                )

                with (
                    mock.patch.object(f13_tool, "ROOT", iso_root),
                    mock.patch.object(f13_tool.media_tools, "run_ffmpeg", side_effect=_fake_run_ffmpeg),
                    mock.patch.object(f13_tool, "_align_words", side_effect=_fake_align_words),
                    mock.patch.object(f13_free_voice, "verify_key", return_value="mock-free-project"),
                    mock.patch.object(f13_free_voice.requests, "post", side_effect=_fake_post),
                    mock.patch.object(f13_tool, "_load_env_value", side_effect=lambda k: "fake-local-key" if k == "GEMINI_API_KEY" else ""),
                    mock.patch.object(f13_tool, "_sync_compatible_dossier", return_value=None),
                ):
                    # 1) Missing request_authorization.json -> blocked (no bypass, no silent fallback)
                    res_unauth = f13_tool.cmd_voice(args)
                    self.assertFalse(res_unauth["ok"])
                    self.assertEqual(res_unauth["voice_failure"]["code"], "F13_EXTERNAL_REQUEST_AUTHORIZATION_REQUIRED")
                    self.assertIn("alternatives", res_unauth)
                    self.assertEqual(len(captured_payloads), 0)

                    # 2) Authorize 2 TTS requests -> 7 fragments synthesize in exactly 2 multipart requests
                    f13_retry_policy.authorize_project_requests(
                        ep_dir, text_limit=4, tts_limit=2, authorized_by="unittest_offline",
                    )
                    res_ok = f13_tool.cmd_voice(args)
                    self.assertTrue(res_ok["ok"], res_ok)
                    self.assertEqual(res_ok["synthesis_mode"], "multipart")
                    self.assertEqual(res_ok["requests_synthesized"], 2)
                    self.assertEqual(res_ok["multipart_batches"], 2)
                    self.assertEqual(res_ok["cache_hits"], 0)
                    self.assertEqual(res_ok["commercial_status"], "GEMINI_FREE_TIER_VERIFY_TERMS")
                    self.assertEqual(len(captured_payloads), 2)
                    self.assertTrue(all(p["url"].endswith("/v1beta/interactions") for p in captured_payloads))
                    self.assertEqual(sum(len(p["payload"]["input"][0]["content"]) for p in captured_payloads), 7)

                    auth_status = f13_retry_policy.get_request_authorization_status(ep_dir)
                    self.assertEqual(auth_status["used"]["tts"], 2)
                    self.assertEqual(auth_status["limits"]["tts"], 2)

                    ch_words_doc = json.loads((ep_dir / "audio" / "ch01_words.json").read_text(encoding="utf-8"))
                    ep_words_doc = json.loads((ep_dir / "audio" / "episode_words.json").read_text(encoding="utf-8"))
                    srt_text = (ep_dir / "packaging" / "subtitles.srt").read_text(encoding="utf-8")

                    self.assertEqual([f["line_id"] for f in ch_words_doc["fragments"]], [f"ch01_{i + 1:02d}" for i in range(7)])
                    self.assertTrue(all("<short" not in w["text"] and "pause>" not in w["text"] for w in ch_words_doc["words"]))
                    self.assertNotIn("<short pause>", srt_text)
                    self.assertEqual(len(ep_words_doc["fragments"]), 7)
                    self.assertTrue(all(f["end_sec"] >= f["start_sec"] for f in ch_words_doc["fragments"]))
                    self.assertTrue((ep_dir / "audio" / "voice_master_raw.wav").is_file())
                    rights = json.loads((ep_dir / "audio" / "voice_rights_report.json").read_text(encoding="utf-8"))
                    self.assertEqual(rights["synthesis_mode"], "multipart")
                    self.assertFalse(rights["commercial_cleared"])

                    # 3) Second run -> 100% cache hit, 0 API requests, ledger preserved at 2/2
                    res_cached = f13_tool.cmd_voice(args)
                    self.assertTrue(res_cached["ok"])
                    self.assertEqual(res_cached["requests_synthesized"], 0)
                    self.assertEqual(res_cached["cache_hits"], 2)
                    self.assertEqual(len(captured_payloads), 2)
                    self.assertEqual(f13_retry_policy.get_request_authorization_status(ep_dir)["used"]["tts"], 2)

                    # 4) Modify one fragment -> cache miss blocked by exhausted 2/2 ledger (never auto-resets)
                    script_obj["chapters"][0]["fragments"][0]["text"] = "Texto modificado para probar agotamiento."
                    script_path.write_text(json.dumps(script_obj, ensure_ascii=False, indent=2), encoding="utf-8")
                    res_exhausted = f13_tool.cmd_voice(args)
                    self.assertFalse(res_exhausted["ok"])
                    self.assertIn("F13_REQUEST_AUTHORIZATION_EXHAUSTED:tts", res_exhausted["voice_failure"]["code"])
                    self.assertEqual(len(captured_payloads), 2)

    def test_legacy_single_fragment_cache_reused_without_api_calls(self):
        with tempfile.TemporaryDirectory() as iso_tmp:
            iso_root = pathlib.Path(iso_tmp) / "_f13_iso"
            with isolated_f13_environment(iso_root):
                ep_dir = iso_root / "episode_legacy_cache"
                ep_dir.mkdir(parents=True, exist_ok=True)
                (ep_dir / "expediente.json").write_text(json.dumps({"episode_id": ep_dir.name}), encoding="utf-8")
                (ep_dir / "episode_state.json").write_text(json.dumps({"episode_id": ep_dir.name}), encoding="utf-8")
                script_obj = {
                    "schema_version": 1,
                    "provider": "gemini-tts",
                    "voice": "Charon",
                    "model": "gemini-3.8-flash-tts",
                    "style_prompt": "Base sobria.",
                    "aligner": "faster-whisper",
                    "chapters": [
                        {
                            "chapter_id": "ch01",
                            "fragments": [
                                {"line_id": "ch01_01", "delivery": "Calma.", "text": "Primera frase breve."},
                                {"line_id": "ch01_02", "delivery": "Firme.", "text": "Segunda frase breve."},
                            ],
                        }
                    ],
                }
                script_path = ep_dir / "voice_script.json"
                script_path.write_text(json.dumps(script_obj, ensure_ascii=False, indent=2), encoding="utf-8")
                f13_retry_policy.authorize_project_requests(ep_dir, text_limit=2, tts_limit=2, authorized_by="unittest")

                fake_wav = _make_synthetic_wav_bytes(duration_sec=1.2)
                calls = []

                def _fake_post(url, headers=None, json=None, timeout=None, allow_redirects=False):
                    calls.append(json)
                    return _make_fake_interactions_response(fake_wav)

                with (
                    mock.patch.object(f13_tool, "ROOT", iso_root),
                    mock.patch.object(f13_tool.media_tools, "run_ffmpeg", side_effect=_fake_run_ffmpeg),
                    mock.patch.object(f13_tool, "_align_words", side_effect=_fake_align_words),
                    mock.patch.object(f13_free_voice, "verify_key", return_value="mock-free-project"),
                    mock.patch.object(f13_free_voice.requests, "post", side_effect=_fake_post),
                    mock.patch.object(f13_tool, "_load_env_value", side_effect=lambda k: "fake-key" if k == "GEMINI_API_KEY" else ""),
                    mock.patch.object(f13_tool, "_sync_compatible_dossier", return_value=None),
                ):
                    args_single = argparse.Namespace(
                        episode=str(ep_dir), script=str(script_path), chapter="ch01", provider="",
                        voice="", model="", aligner="faster-whisper", whisper_model="base",
                        global_speed=None, no_multipart=True,
                    )
                    res1 = f13_tool.cmd_voice(args_single)
                    self.assertTrue(res1["ok"])
                    self.assertEqual(len(calls), 2)

                    # Re-run in default multipart mode -> reuses legacy single-fragment cache with 0 API calls!
                    args_mp = argparse.Namespace(**{**vars(args_single), "no_multipart": False})
                    res2 = f13_tool.cmd_voice(args_mp)
                    self.assertTrue(res2["ok"])
                    self.assertEqual(res2["requests_synthesized"], 0)
                    self.assertEqual(res2["cache_hits"], 2)
                    self.assertEqual(len(calls), 2)

    def test_operation_budget_and_model_fallback_preserved(self):
        with tempfile.TemporaryDirectory() as iso_tmp:
            with isolated_f13_environment(pathlib.Path(iso_tmp) / "_f13_iso"):
                fake_wav = _make_synthetic_wav_bytes(duration_sec=1.5)
                calls = []

                class _Resp503:
                    status_code = 503
                    headers = {}
                    text = "unavailable"

                    def json(self):
                        return {"error": {"message": "unavailable"}}

                def _fake_post(url, headers=None, json=None, timeout=None, allow_redirects=False):
                    calls.append(json["model"])
                    if len(calls) == 1:
                        return _Resp503()
                    return _make_fake_interactions_response(fake_wav)

                op_id = f13_retry_policy.make_operation_id("generation", iso_tmp, "tts", "mp_budget_test")
                with (
                    mock.patch.object(f13_free_voice, "verify_key", return_value="mock-free-project"),
                    mock.patch.object(f13_free_voice.requests, "post", side_effect=_fake_post),
                    f13_retry_policy.operation_budget(
                        op_id,
                        operation_kind="generation",
                        stage="audio",
                        provider="google_gemini_tts",
                        sleep_fn=lambda _s: None,
                    ) as budget,
                ):
                    wav, meta = f13_free_voice.generate_multipart(
                        [
                            {"text": "Primera frase.", "delivery": "Calma."},
                            {"text": "Segunda frase.", "delivery": "Firme."},
                        ],
                        "fake-local-key",
                        voice="Charon",
                        models=(f13_free_voice.MODEL, f13_free_voice.LITE_MODEL),
                        style="Base vocal.",
                        block_id="ch01_b01",
                    )
                    self.assertTrue(wav.startswith(b"RIFF"))
                    self.assertEqual(meta["model"], f13_free_voice.LITE_MODEL)
                    self.assertTrue(meta["multipart"])
                    self.assertEqual(meta["parts_count"], 2)
                    self.assertEqual(calls, [f13_free_voice.MODEL, f13_free_voice.LITE_MODEL])
                    self.assertEqual(budget.attempts_used, 2)


if __name__ == "__main__":
    unittest.main()
