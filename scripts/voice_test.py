"""Erzeugt Hoerproben mehrerer deutscher Stimmen (nur fuer den Stimmen-Test).
Laeuft auf GitHub Actions (freies Internet). Jede Stimme einzeln abgesichert."""
import glob, os, subprocess, sys, traceback
import numpy as np, soundfile as sf
from huggingface_hub import hf_hub_download, snapshot_download

OUT = sys.argv[1] if len(sys.argv) > 1 else "voice_samples"
os.makedirs(OUT, exist_ok=True)
# Neutraler Testtext, kein Inhalt kommender Folgen (Repo ist oeffentlich).
TEXT = ("Es ist kurz vor zehn. Ich schalte die Lampe ein und gehe den langen Flur entlang. "
        "Irgendwo tropft Wasser. Dann hoere ich Schritte, obwohl ich allein bin. "
        "Ich bleibe stehen und halte den Atem an.")

def piper(name, repo, path):
    m = hf_hub_download(repo, path + ".onnx"); hf_hub_download(repo, path + ".onnx.json")
    subprocess.run([sys.executable, "-m", "piper", "-m", m, "-f", f"{OUT}/{name}.wav",
                    "--length-scale", "1.05"], input=TEXT.encode(), check=True)

def piper_mio():
    d = snapshot_download("Muckylixx/MIO-TTS-V3")
    m = glob.glob(d + "/**/*.onnx", recursive=True)[0]
    subprocess.run([sys.executable, "-m", "piper", "-m", m, "-f", f"{OUT}/piper_mio_v3.wav"],
                   input=TEXT.encode(), check=True)

def kokoro(name, wfile, vfile):
    import torch
    from kokoro import KModel, KPipeline
    cfg = hf_hub_download("Thorsten-Voice/Kokoro", "config.json")
    w = hf_hub_download("Thorsten-Voice/Kokoro", wfile)
    v = torch.load(hf_hub_download("Thorsten-Voice/Kokoro", vfile), map_location="cpu", weights_only=True)
    model = KModel(repo_id="hexgrad/Kokoro-82M", config=cfg, model=w).eval()
    pipe = KPipeline(lang_code="d", repo_id="hexgrad/Kokoro-82M", model=model)
    g2p = pipe.g2p
    def fix(t):
        ps, tok = g2p(t)
        return ps.replace("\u028f", "y"), tok
    pipe.g2p = fix
    for sp in (0.92, 1.0):
        a = np.concatenate([x for _, _, x in pipe(TEXT, voice=v, speed=sp)])
        sf.write(f"{OUT}/{name}_tempo{int(sp*100)}.wav", a, 24000)

R = "rhasspy/piper-voices"
jobs = [
    ("piper_thorsten_high", lambda: piper("piper_thorsten_high", R, "de/de_DE/thorsten/high/de_DE-thorsten-high")),
    ("piper_thorsten_emotional", lambda: piper("piper_thorsten_emotional", R, "de/de_DE/thorsten_emotional/medium/de_DE-thorsten_emotional-medium")),
    ("piper_mio_v3", piper_mio),
    ("kokoro_thorsten_ep5", lambda: kokoro("kokoro_thorsten_ep5", "model.pth", "voices/thorsten.pt")),
    ("kokoro_thorsten_ep10", lambda: kokoro("kokoro_thorsten_ep10", "model_ep10.pth", "voices/thorsten_ep10.pt")),
]
ok = []
for n, f in jobs:
    try:
        f(); ok.append(n); print("OK", n)
    except Exception:
        print("FEHLER", n); traceback.print_exc()
open(f"{OUT}/_ergebnis.txt", "w").write("erzeugt: " + ", ".join(ok) + "\n")
