"""Generate distinct F13 procedural effects, metadata, and an offline review gallery."""
from hashlib import sha256
import html
import json
from pathlib import Path
import sys
import wave

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from media_tools import atomic_write_json

PUBLIC = ROOT / "remotion/public"
CATALOG = ROOT / "config/f13_sound_library.json"
RIGHTS = ROOT / "config/f13_asset_rights_catalog.json"
RATE = 32000
# Each row names an audible gesture. Parameters are duration, pitch/color and rhythm/texture.
RECIPES = {
    "cinematic_impacts": ("impact", "impact", "surprise", "cut", -17, [
        ("heavy door strike", .68, 62, 1), ("low double impact", .78, 48, 2), ("metallic crack", .29, 990, 1),
        ("wooden slam", .42, 188, 1), ("airburst", .55, 343, 3), ("deep distant boom", 1.85, 38, 1), ("stone cluster", .9, 104, 4)]),
    "whooshes": ("sweep", "transition", "movement", "j_cut", -23, [
        ("short reverse pass", .38, 370, 1), ("long broad pass", 1.3, 530, 1), ("close air rush", .61, 1190, 2),
        ("low tunnel pass", 1.45, 88, -1), ("sweep across cuts", .8, 470, 3), ("cloth pass", .25, 260, -1), ("bright arc", .98, 1800, 1)]),
    "risers_downlifters": ("glide", "anticipation", "tension", "j_cut", -24, [
        ("slow tonal rise", 2.4, 85, 1), ("thin whistle build", 1.1, 440, 1), ("granular approach", 1.7, 290, 4),
        ("low tonal descent", 2.35, 104, -1), ("bright drop away", .95, 880, -1), ("two-step ascent", 1.45, 167, 2), ("subside and settle", 3.2, 62, -2)]),
    "tension_psicologica": ("pulse", "pressure", "tension", "j_cut", -27, [
        ("close pulse", 2.2, 55, 4), ("dissonant oscillation", 3.6, 91, 7), ("uneven breathing texture", 4.4, 136, 3),
        ("quivering bass", 2.7, 38, 8), ("tight ticking", 2.0, 312, 9), ("tremor then pause", 2.5, 66, 5), ("almost still pressure", 4.8, 43, 2)]),
    "suspenso": ("texture", "anticipation", "suspense", "j_cut", -27, [
        ("covered room swell", 3.3, 89, 1), ("distant pressure flicker", 2.1, 167, 5), ("reverse corridor breath", 1.8, 410, 2),
        ("hollow resonant wire", 3.8, 590, 3), ("dark granular veil", 4.3, 245, 9), ("rattling air", 1.2, 960, 7), ("single shadow pass", 2.4, 105, 1)]),
    "conflicto_emocional": ("pulse", "friction", "conflict", "mid", -25, [
        ("interrupted heartbeat", 2.1, 47, 3), ("two competing pulses", 3.1, 77, 6), ("broken mechanical beat", 1.18, 147, 3),
        ("close pressured step", 1.62, 63, 4), ("hollow disagreement", 1.7, 286, 2), ("strain under load", 2.6, 108, 5), ("hesitation at threshold", 1.4, 202, 2)]),
    "revelaciones": ("chime", "reveal", "clarity", "cut", -20, [
        ("single high insight", .65, 711, 1), ("ascending harmonic pair", .85, 480, 2), ("frost spark", 1.27, 981, 4),
        ("glassy arrival", .92, 540, 3), ("low to light", 1.8, 212, 3), ("clear bracket opening", 1.0, 824, 2), ("wide reveal bell", 2.2, 311, 1)]),
    "transformacion": ("glide", "turn", "hope", "j_cut", -24, [
        ("elastic shift", 1.34, 225, 4), ("pitch lifts and steadies", 1.57, 167, 1), ("warm double bend", 1.3, 282, 2),
        ("tape recovers speed", .85, 153, 4), ("ascending shape breaks", 1.5, 181, 3), ("clarity unfolds", 2.3, 330, 2), ("break then restart", 1.68, 91, 5)]),
    "resolucion": ("chime", "release", "relief", "l_cut", -24, [
        ("soft landing fifth", 1.9, 204, -2), ("quiet low bell", 2.2, 161, 1), ("descending wood tones", 1.43, 447, -3),
        ("open two note ending", 2.4, 236, -2), ("settling glass pulse", 2.85, 540, -2), ("warm release interval", 2.6, 283, -3), ("single soft close", 1.21, 375, 1)]),
    "foley_cotidiano": ("foley", "physical_action", "grounded", "action", -25, [
        ("pencil on paper", .72, 890, 5), ("chair slides", .98, 215, 2), ("two shoes floor", 1.24, 95, 2),
        ("cloth pulled", .57, 345, 4), ("paper crease", .45, 1360, 3), ("cup on desk", .28, 621, 1), ("drawer closes", .63, 112, 2)]),
    "ambientes": ("texture", "room", "neutral", "bed", -33, [
        ("quiet room tone", 5.1, 90, 1), ("window rain", 5.6, 490, 18), ("low fan air", 4.9, 121, 10),
        ("distant street wash", 6.3, 208, 5), ("office electrical hush", 5.7, 69, 4), ("night air", 5.3, 451, 3), ("filtered ventilation", 4.6, 346, 8)]),
    "motion_graphics": ("sweep", "graphic", "focus", "cut", -26, [
        ("node draws", .7, 965, 3), ("section card folds", .54, 270, -2), ("line traces", .58, 655, 1),
        ("orbit reveal", 1.0, 390, 2), ("mask closes", .48, 515, -1), ("step marker slides", .32, 720, 1), ("chart path settles", .71, 985, -2)]),
    "interfaces_digitales": ("digital", "interface_action", "focus", "action", -25, [
        ("confirm single", .17, 770, 1), ("reject low double", .38, 205, -2), ("select three states", .37, 580, 3),
        ("notification two tone", .43, 910, 2), ("timer ends", .63, 590, 5), ("toggle dry", .13, 385, 1), ("cursor progressive", .69, 610, 6)]),
    "metaforas_sonoras": ("foley", "symbol", "insight", "mid", -24, [
        ("domino across desk", 1.42, 254, 8), ("tight cord snaps", .51, 410, 1), ("grit drips away", 1.34, 1360, 13),
        ("chain relaxes", 1.13, 395, 5), ("page ripped slowly", .76, 779, 5), ("lock opens unevenly", .79, 350, 3), ("stone rolls then stops", 1.34, 141, 7)]),
    "microinteracciones": ("digital", "micro", "attention", "action", -28, [
        ("small dial detent", .12, 255, 1), ("tap with short bounce", .18, 514, 2), ("double contact", .21, 445, 2),
        ("small glass tap", .28, 1560, 1), ("soft key release", .11, 702, -1), ("tiny latch", .22, 812, 3), ("brief interface tick", .08, 1066, 1)]),
}
REUSE = {
    "sfx/card_swipe_air.wav": "whooshes", "sfx/glass_whoosh.wav": "whooshes", "sfx/f13p312_hit.wav": "cinematic_impacts",
    "sfx/laser_node_pop.wav": "motion_graphics", "sfx/f13p312_marker_scratch.wav": "foley_cotidiano",
    "sfx/mech_keyboard_typing.wav": "foley_cotidiano", "sfx/mouse_click.wav": "microinteracciones",
    "sfx/f13p312_notif_ping.wav": "interfaces_digitales", "sfx/sub_drop.wav": "risers_downlifters",
    "sfx/f13p312_tape_stop.wav": "transformacion",
}
VISUAL = {"physical_action": ["physical", "observed_gesture"], "interface_action": ["interface"], "micro": ["physical", "interface"],
          "graphic": ["motion"], "symbol": ["metaphor", "motion"], "room": ["room", "physical", "motion"]}


def synth(family, duration, frequency, rhythm, seed):
    t = np.arange(round(duration * RATE)) / RATE
    u = t / duration
    rng = np.random.default_rng(seed)
    noise = rng.normal(0, 1, len(t))
    smooth = np.convolve(noise, np.ones(18) / 18, mode="same")
    result = np.zeros_like(t)
    pulses = abs(rhythm)
    wave_from = lambda hz: np.sin(np.cumsum(hz * np.ones_like(t)) * (2 * np.pi / RATE))
    if family in ("impact", "foley", "digital", "chime"):
        start = np.linspace(.014, duration * .67, pulses) if pulses > 1 else (.014,)
        for i, onset in enumerate(start):
            e = np.maximum(0, t - onset)
            shape = (t >= onset) * (1 - np.exp(-e * (310 if family == "foley" else 1000)))
            decay = {"foley": .14, "impact": .20, "digital": .086, "chime": .34}[family]
            shape *= np.exp(-e / min(duration / 2.4, decay * (1.2 if pulses == 1 else .75)))
            note = frequency * 2 ** ((np.sign(rhythm) * i * (3 if family == "chime" else 2)) / 12)
            if family == "foley":
                signal = .82 * smooth + .25 * wave_from(note * (1 + .09 * np.sin(t * 21)))
            elif family == "impact":
                signal = .78 * wave_from(note * (.35 + .65 * np.exp(-e * 12))) + .5 * smooth * np.exp(-e * 48)
            elif family == "digital":
                signal = .64 * wave_from(note) + .10 * wave_from(note * 2.01)
            else:
                signal = .73 * wave_from(note) + .16 * wave_from(note * 2.72) * np.exp(-e * 10)
            result += shape * signal * (.85 ** i)
    elif family in ("glide", "sweep"):
        bend = u if rhythm > 0 else 1 - u
        freq = frequency * (.3 + 1.65 * bend ** (1 + pulses / 4))
        contour = np.sin(np.pi * u) ** (1.25 + .1 * pulses)
        if pulses > 1:
            contour *= .65 + .35 * np.sin(np.pi * pulses * u)**2
        result = contour * ((.43 if family == "glide" else .13) * wave_from(freq) + (.19 if family == "glide" else .9) * smooth)
    else:
        wobble = .5 + .5 * np.sin(2 * np.pi * (pulses / duration) * t + .5 * np.sin(t * 4.7))
        contour = np.sin(np.pi * u)**(.58 if family == "texture" else 1.1)
        result = contour * (.52 * wave_from(frequency * (1 + .023*np.sin(t * 5))) +
                            .26 * wave_from(frequency * 1.019) + (.6 if family == "texture" else .2) * smooth)
        result *= .32 + .68 * wobble**(1 if family == "texture" else 2)
    fade = min(len(t)//8, int(.045 * RATE))
    result[:fade] *= np.linspace(0,1,fade)
    result[-fade:] *= np.linspace(1,0,fade)
    return np.asarray(result / max(.01, np.max(np.abs(result))) * .66 * 32767, dtype="<i2")


def main():
    rights = json.loads(RIGHTS.read_text(encoding="utf-8-sig"))
    old = {item["path"]: item for item in json.loads(CATALOG.read_text(encoding="utf-8"))["effects"]} if CATALOG.exists() else {}
    entries = []
    output = PUBLIC / "sfx/f13p33"
    output.mkdir(parents=True, exist_ok=True)
    for category,(family,function,emotion,position,gain,items) in RECIPES.items():
        for name,seconds,pitch,pulses in items:
            slug = name.replace(" ", "_")
            path = output / f"{slug}.wav"
            rel = path.relative_to(PUBLIC).as_posix()
            if path.exists() and sha256(path.read_bytes()).hexdigest() != old.get(rel, {}).get("sha256"):
                raise ValueError(f"Archivo existente sin evidencia coincidente: {rel}")
            if not path.exists():
                seed = int(sha256(name.encode()).hexdigest()[:8], 16)
                with wave.open(str(path), "wb") as file:
                    file.setparams((1,2,RATE,0,"NONE","not compressed"))
                    file.writeframes(synth(family,seconds,pitch,pulses,seed).tobytes())
            entries.append((name, rel, category, function, emotion, position, gain, "procedural_local"))
    for rel, category in REUSE.items():
        _, function, emotion, position, gain, _ = RECIPES[category]
        entries.append((Path(rel).stem, rel, category, function, emotion, position, gain, "p312_reused"))
    records = []
    for name, rel, category, function, emotion, position, gain, origin in entries:
        path = PUBLIC / rel
        with wave.open(str(path), "rb") as source:
            sample_rate = source.getframerate()
            time_sec = round(source.getnframes()/sample_rate,3)
            raw = np.frombuffer(source.readframes(source.getnframes()),dtype="<i2")
        checksum = sha256(path.read_bytes()).hexdigest()
        spectrum = np.abs(np.fft.rfft(raw.astype(float)))**2
        hz = np.fft.rfftfreq(len(raw), 1/sample_rate)
        speech_band = round(float(spectrum[(hz >= 950) & (hz <= 3600)].sum()/max(1.,spectrum.sum())), 3)
        records.append(dict(name=name, path=rel, category=category, emotion=emotion, duration_sec=time_sec,
                            intensity={"impact":.86,"anticipation":.62,"pressure":.57,"friction":.61,
                                       "reveal":.59,"room":.23,"release":.32}.get(function,.44),
                            function=function, visual=VISUAL.get(function,["editorial"]), position=position,
                            priority=3 if function in {"reveal","impact","physical_action"} else 2,
                            gain_db=gain, episode_reuse_limit=2, min_gap_sec=42, brand_motif=category=="microinteracciones",
                            origin=origin, rights_status="pending_review", sha256=checksum, speech_band_energy=speech_band,
                            waveform=[round(float(np.max(np.abs(chunk.astype(np.int32))))/32768,3) for chunk in np.array_split(raw,40)]))
    atomic_write_json(str(CATALOG), {"schema_version":1,"effects":records,"controls":[{"category":"silencios_dramaticos",
                     "function":"duck_beds","voice":"locked","duration_sec":.5}]})
    rights["sound_candidates"] = {item["path"]: {"sha256":item["sha256"],"origin":item["origin"],
        "proof":"scripts/build_f13_sound_library.py" if item["origin"]=="procedural_local" else "P3.1.2 catalog",
        "license":"Uso comercial interno sujeto a acreditación y aprobación humana","status":"PENDING_HUMAN_APPROVAL"}
        for item in records}
    atomic_write_json(str(RIGHTS),rights)
    cards = []
    for row in records:
        wavebars = "".join(f'<i style="height:{max(7,v*100):.1f}%"></i>' for v in row["waveform"])
        cards.append(f'<article data-category="{row["category"]}"><strong>{html.escape(row["name"])}</strong><small>{row["category"]} · {row["emotion"]} · {row["duration_sec"]} s</small><div class="wave">{wavebars}</div><audio controls preload="none" src="../remotion/public/{row["path"]}"></audio></article>')
    page = ('<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>REINICIA · Biblioteca sonora</title><style>body{background:#09111c;color:#e0eaf4;font:16px system-ui;padding:2em}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:15px}article{background:#122335;padding:1em;border-radius:8px}small{display:block;margin:.4em 0}.wave{height:32px;display:flex;align-items:center;gap:2px}.wave i{background:#69dbc4;width:3px}audio{width:100%}input{padding:.5em;margin:1em 0}</style>'
            '<h1>Biblioteca sonora de REINICIA</h1><p>Recursos procedurales para revisión comercial y escucha.</p><label>Buscar por nombre, categoría o emoción <input id="filter"></label><main>'
            + "".join(cards) + '</main><script>filter.oninput=()=>document.querySelectorAll("article").forEach(c=>c.hidden=!c.innerText.toLowerCase().includes(filter.value.toLowerCase()));</script>')
    (ROOT/"work/f13_p33_sound_gallery.html").write_text(page,encoding="utf-8")
    print(f"{len(records)} efectos documentados.")


if __name__ == "__main__":
    main()
