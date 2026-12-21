"""Folgen-JSON -> Video (1080x1920, 30 fps)."""
import json
import math
import random
import subprocess
import tempfile
import zlib
from pathlib import Path

import cairocffi as cairo
import cv2
import numpy as np

from . import audio as A
from . import backgrounds, figures, props
from . import overlays as O
from .captions import CaptionTrack, words_timing
from .draw import OH, OW, PH, PW
from .fx import Fx, flicker_value
from . import look as LOOK

SHOT_LEN = {"ruhig": 3.0, "normal": 2.4, "schnell": 1.5}
TAIL = 0.45          # Atempause nach dem Sprechen
LEAD = 0.25          # Beginn der Sprache in der Szene


def compose_plate(bg_name, characters, key=None, prop_specs=None):
    """Hintergrund + Figuren (mit additiven Lichtkegeln) zu einer Bühne. key = Phasen je Figur (Animation)."""
    img, floor = backgrounds.render_background(bg_name)
    bgra = np.ascontiguousarray(np.dstack([img, np.full(img.shape[:2], 255, np.uint8)]))
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, PW, PH, data=bgra, stride=PW * 4)
    ctx = cairo.Context(surf)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    for spec in prop_specs or []:
        props.draw_prop(ctx, spec, floor, PW, q=(key[len(characters or [])] if key and len(key) > len(characters or []) else 0))
    for i, spec in enumerate(characters or []):
        figures.draw_character(ctx, spec, floor, PW, q=(key[i] if key else 0))
    surf.flush()
    plate = bgra[:, :, :3].copy()
    return plate, floor


KAMERA = {            # (Zoom-Zusatz, Hoehe cy, Schwenk in px)
    "weit": (-0.02, 0.50, 40),
    "normal": (0.0, 0.50, 90),
    "nah": (0.30, 0.38, 60),
    "tief": (0.12, 0.62, 80),
    "schwenk": (0.06, 0.50, 260),
}


def shots_for(scene_id, dur, tempo, fig_x, faktor=1.0, kamera="normal"):
    kz, ky, pan = KAMERA.get(kamera, KAMERA["normal"])
    seg = SHOT_LEN.get(tempo, SHOT_LEN["normal"]) * faktor
    n = max(1, int(round(dur / seg)))
    rng = random.Random(zlib.crc32(scene_id.encode()))
    shots = []
    for i in range(n):
        z0 = 1.02 + kz + rng.random() * 0.06
        z1 = z0 + (0.07 + rng.random() * 0.06) * (1 if rng.random() < 0.7 else -0.6)
        cx = (fig_x if fig_x is not None else PW / 2) + rng.uniform(-pan, pan) + (PW / 2 - (fig_x or PW / 2)) * 0.3
        cy = PH * (ky + rng.uniform(-0.03, 0.04))
        shots.append((dur * i / n, dur * (i + 1) / n, max(z0, 1.0), max(z1, 1.0), cx, cy))
    return shots


def camera(plate, z, cx, cy):
    vw, vh = OW / z, OH / z
    cx = min(max(cx, vw / 2), PW - vw / 2)
    cy = min(max(cy, vh / 2), PH - vh / 2)
    m = np.array([[z, 0, -z * (cx - vw / 2)], [0, z, -z * (cy - vh / 2)]], dtype=np.float32)
    return cv2.warpAffine(plate, m, (OW, OH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def load_episode(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def plan_scenes(ep):
    """Fügt die Abstimmungs-Szene am Ende an."""
    scenes = [dict(s) for s in ep["scenes"]]
    cta = ep.get("cta")
    if cta:
        frage = cta["question"]
        scenes.append({
            "id": "cta", "background": scenes[-1]["background"], "characters": [], "voice": frage,
            "seconds": 5, "tempo": "ruhig", "_cta": cta,
        })
    return scenes


def render_episode(ep_path, out_mp4, fps=30, voice=True, limit_seconds=None, workdir=None, log=print):
    ep = load_episode(ep_path)
    scenes = plan_scenes(ep)
    work = Path(workdir or tempfile.mkdtemp(prefix="nacht_"))
    work.mkdir(parents=True, exist_ok=True)

    # 1) Sprache erzeugen und Szenenlängen bestimmen
    voice_clips, durations, have_voice = [], [], False
    for i, sc in enumerate(scenes):
        dur = float(sc["seconds"])
        clip = None
        if voice and sc.get("voice"):
            raw, flt = work / f"v{i}_raw.wav", work / f"v{i}.wav"
            if A.speak(sc["voice"], raw) and A.filter_voice(raw, flt, sc.get("sprecher", "mika")):
                clip = A.read_wav(flt)
                dur = max(dur, len(clip) / A.SR + LEAD + TAIL)
                have_voice = True
        durations.append(dur)
        voice_clips.append(clip)
    if voice and not have_voice:
        log("Hinweis: keine Sprachausgabe (Piper oder Modell fehlt), Video wird ohne Stimme erzeugt.")

    starts = np.concatenate([[0.0], np.cumsum(durations)])
    total = float(starts[-1])
    if limit_seconds:
        total = min(total, float(limit_seconds))

    # 2) Ton mischen
    clips = [(starts[i] + LEAD, c) for i, c in enumerate(voice_clips) if c is not None]
    events = []
    for i, sc in enumerate(scenes):
        for k, name in enumerate(sc.get("sfx", [])):
            events.append((starts[i] + 0.4 + 0.7 * k, name))
        if i > 0 and sc.get("background") != scenes[i - 1].get("background"):
            events.append((starts[i] - 0.05, "whoosh"))
        for ov in sc.get("overlays", []):
            nm = A.OVERLAY_SFX.get(ov.get("type"))
            if nm:
                events.append((starts[i] + float(ov.get("start", 0.3)), nm))
        if i == len(scenes) - 1 and starts[i] > 2.4:
            events.append((starts[i] - 2.2, "riser"))
            events.append((starts[i] + 0.1, "bass"))
        if i == len(scenes) - 2:
            events.append((starts[i] + 0.2, "herzschlag"))
    track = A.mix(total, clips, events, ton=LOOK.ton())
    wav = work / "mix.wav"
    A.write_wav(wav, track)
    wav_n = work / "mix_norm.wav"
    if A.normalize(wav, wav_n):
        wav = wav_n

    # 3) Video: Bilder an ffmpeg schicken
    look = LOOK.load()
    fx = Fx()
    nacht = ep.get("nacht")
    zaehler = O.Zaehler(nacht["nr"], nacht.get("von", 100)) if nacht else None
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24",
           "-s", f"{OW}x{OH}", "-r", str(fps), "-i", "-", "-i", str(wav),
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-maxrate", "3500k", "-bufsize", "7M",
           "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(out_mp4)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    frame_i = 0
    try:
        for i, sc in enumerate(scenes):
            if starts[i] >= total:
                break
            chars = sc.get("characters", [])
            plates = {}

            def get_plate(tt, sc=sc, chars=chars, plates=plates):
                key = figures.plate_key(chars, tt) + ((int(tt * 6) % 8,) if sc.get("requisiten") else ())
                if key not in plates:
                    if len(plates) >= 16:
                        plates.pop(next(iter(plates)))
                    plates[key] = compose_plate(sc["background"], chars, key, sc.get("requisiten"))[0]
                return plates[key]

            fig_x = chars[0].get("x", 0.5) * PW if chars else None
            shots = shots_for(sc["id"], durations[i], sc.get("tempo", "normal"), fig_x, look["schnittlaenge_faktor"], sc.get("kamera", "normal"))
            if "_cta" in sc:
                overs = [O.Cta(sc["_cta"]["question"], sc["_cta"]["options"])]
                caps = None
            else:
                overs = [O.build(s) for s in sc.get("overlays", [])]
                if sc.get("voice"):
                    t_end = durations[i] - TAIL if voice_clips[i] is not None else durations[i] - 0.3
                    words = sc.get("_words") or words_timing(sc["voice"], LEAD, max(t_end, LEAD + 0.5))
                    caps = CaptionTrack(words)
                else:
                    caps = None
            n_frames = int(round(durations[i] * fps))
            for f in range(n_frames):
                if (starts[i] + f / fps) >= total:
                    break
                t = f / fps
                sh = next((s for s in shots if s[0] <= t < s[1]), shots[-1])
                u = (t - sh[0]) / max(sh[1] - sh[0], 1e-6)
                z = sh[2] + (sh[3] - sh[2]) * u + look["zoom_ruck"] * math.exp(-(t - sh[0]) / 0.07)
                frame = camera(get_plate(t), z, sh[4], sh[5])
                frame = fx.apply(frame, frame_i, fps, flicker=flicker_value(frame_i, fps, sc.get("licht", "ruhig")),
                                 fog_amount=look["nebel"], grain_amount=look["korn"])
                if zaehler is not None and "_cta" not in sc:
                    zaehler.draw(frame, t, durations[i])
                for o in overs:
                    o.draw(frame, t, durations[i])
                if caps is not None:
                    caps.draw(frame, t, int(OH * look["untertitel_y"]), int(look["untertitel_groesse"]))
                proc.stdin.write(frame.tobytes())
                frame_i += 1
    finally:
        proc.stdin.close()
        rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg beendete mit Fehler {rc}")
    log(f"Fertig: {out_mp4} ({frame_i} Bilder, {frame_i / fps:.1f} s, Stimme: {'ja' if have_voice else 'nein'})")
    return {"frames": frame_i, "seconds": frame_i / fps, "voice": have_voice}
