#!/usr/bin/env python3
"""Produktion einer Folge in einem Schritt: pruefen, rendern, Video an den Upload uebergeben.

  python3 scripts/produce.py story/episodes/EP01.json veroeffentlichung/EP01.json [--no-push] [--nur-uebergabe]

- prueft die Folge (scripts/validate_scene.py) und die Veroeffentlichungsdaten
- rendert nach out/EPxx.mp4 (Stimme Kokoro, Lautheit, Groessenlimit-Pruefung)
- legt Video + meta.json auf den Branch "upload" (loest den Upload-Workflow aus), ausser --no-push
- --nur-uebergabe: rendert nicht neu, nutzt das vorhandene out/EPxx.mp4 (nach --no-push und Pruefung)
Gibt keinen Sprechtext aus (das Repo ist oeffentlich, Spoiler-Schutz).
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
MAX_MB = 95
MAX_MAENGEL = 2          # aus scripts/qualitaet.py; mehr Maengel = kein Rendern, kein Upload


def run(cmd, cwd=ROOT, check=True):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise SystemExit(f"Fehler bei {' '.join(cmd[:3])}: {r.stderr.strip()[:300]}")
    return r


def probe(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,duration",
             "-of", "json", str(path)])
    return json.loads(r.stdout)["streams"]


def qualitaet(ep):
    """Maengel aus scripts/qualitaet.py als kurze Saetze."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import qualitaet as Q
    return [f"{m['wert']}: {m['ist']} statt {m['soll']} ({m['tun']})" for m in Q.pruefe(ep)["maengel"]]


def helligkeiten(path):
    """Mittlere Helligkeit (0..255) alle 0,5 s."""
    b, h = 54, 96
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"fps=2,scale={b}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True)
    n = b * h
    return [sum(r.stdout[i:i + n]) / n for i in range(0, len(r.stdout) - n + 1, n)]


def bildfehler(path, werte=None):
    """Weiss ueberstrahlte oder schwarze Strecken (mindestens 1 s) finden."""
    w = helligkeiten(path) if werte is None else werte
    out = []
    for name, schlecht in (("ueberstrahlt", lambda v: v > 175), ("schwarz", lambda v: v < 7)):
        for i in range(len(w) - 1):
            if schlecht(w[i]) and schlecht(w[i + 1]):
                out.append(f"{name} ab Sekunde {i / 2:.1f}")
                break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("meta")
    ap.add_argument("--no-push", action="store_true")
    ap.add_argument("--nur-uebergabe", action="store_true")
    a = ap.parse_args()
    ep_path, meta_path = ROOT / a.episode, ROOT / a.meta
    ep = json.loads(ep_path.read_text(encoding="utf-8"))
    meta = json.loads(meta_path.read_text(encoding="utf-8"))

    for k in ("titel", "beschreibung"):
        if not str(meta.get(k, "")).strip():
            raise SystemExit(f"Veroeffentlichungsdaten: Feld '{k}' fehlt")
    if "KI" not in meta["beschreibung"]:
        raise SystemExit("Beschreibung muss die KI-Kennzeichnung nennen")

    r = run([sys.executable, "scripts/validate_scene.py", a.episode], check=False)
    if r.returncode != 0:
        raise SystemExit("Folge besteht die Pruefung nicht:\n" + r.stdout.strip())
    q = qualitaet(ep)
    if len(q) > MAX_MAENGEL:
        raise SystemExit(f"Folge hat {len(q)} Qualitaetsmaengel, erlaubt sind {MAX_MAENGEL}:\n- " + "\n- ".join(q))
    out = ROOT / "out" / f"EP{int(ep['folge']):02d}.mp4"
    out.parent.mkdir(exist_ok=True)
    if a.nur_uebergabe:
        if not out.exists():
            raise SystemExit("--nur-uebergabe: out/EPxx.mp4 fehlt, erst ohne diese Option rendern")
    else:
        r = subprocess.run([sys.executable, "scripts/render_episode.py", a.episode, "--out", str(out)], cwd=ROOT)
        if r.returncode != 0 or not out.exists():
            raise SystemExit("Rendern fehlgeschlagen")

    st = probe(out)
    v = next(s for s in st if s["codec_type"] == "video")
    dur = float(v.get("duration", 0))
    if (v["width"], v["height"]) != (1080, 1920) or not any(s["codec_type"] == "audio" for s in st):
        raise SystemExit("Video hat falsches Format oder keinen Ton")
    mb = out.stat().st_size / 1e6
    if mb > MAX_MB:
        raise SystemExit(f"Video zu gross ({mb:.0f} MB)")
    fehler = bildfehler(out)
    if fehler:
        raise SystemExit("Bildfehler im fertigen Video: " + "; ".join(fehler))
    print(f"Video ok: {dur:.0f} s, {mb:.1f} MB")

    meta_out = {"episode": ep["folge"], "titel": meta["titel"], "beschreibung": meta["beschreibung"],
                "tags": meta.get("tags", []), "kommentar": meta.get("kommentar", ""),
                "publish_at": meta.get("publish_at"), "options": ["A", "B"]}
    if a.no_push:
        print("--no-push: Uebergabe uebersprungen")
        return
    tmp = Path(tempfile.mkdtemp(prefix="up_"))
    try:
        run(["git", "worktree", "add", "-f", "--detach", str(tmp), "HEAD"])
        (tmp / "upload").mkdir()
        shutil.copy(out, tmp / "upload" / "video.mp4")
        (tmp / "upload" / "meta.json").write_text(json.dumps(meta_out, ensure_ascii=False, indent=2), encoding="utf-8")
        run(["git", "add", "-f", "upload"], cwd=tmp)
        run(["git", "-c", "user.name=serie-bot", "-c", "user.email=serie-bot@users.noreply.github.com",
             "commit", "-q", "-m", f"Upload Folge {ep['folge']}"], cwd=tmp)
        run(["git", "push", "-q", "-f", "origin", "HEAD:refs/heads/upload"], cwd=tmp)
        print("Video liegt auf Branch 'upload' - Upload-Workflow startet.")
    finally:
        run(["git", "worktree", "remove", "--force", str(tmp)], check=False)


if __name__ == "__main__":
    main()
