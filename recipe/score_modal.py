"""Score magistrate arms on the v1.2 set on Modal CPUs (edit.py unchanged, no local memory use)."""
import json
import subprocess
from pathlib import Path

import modal

image = (modal.Image.debian_slim(python_version="3.12")
         .pip_install("torch", "transformers==5.27.1", "peft", "accelerate", "numpy")
         .add_local_dir(Path(__file__).parent / "stage", "/stage"))
app = modal.App("magistrate-score", image=image)
hf = modal.Volume.from_name("hf-cache", create_if_missing=True)

ARMS = {"v8": ["--probe", "q8-3-0.1.npy", "--rms", "0.4492", "--split", "v12-held-out"],
        "lora": ["--lora", "lora-v4", "--split", "v12-held-out", "--ppl", "ppl.txt"],
        "base-ppl2": ["--split", "nothing", "--ppl", "ppl.txt"],
        "v8-ppl": ["--probe", "q8-3-0.1.npy", "--rms", "0.4492", "--split", "nothing", "--ppl", "ppl.txt"]}


@app.function(cpu=8, memory=16384, timeout=3600, volumes={"/root/.cache/huggingface": hf})
def score(name: str) -> str:
    args = ["python", "edit.py", "pairs.json", f"/tmp/{name}.json", "none", *ARMS[name]]
    r = subprocess.run(args, cwd="/stage", capture_output=True, text=True)
    print(name, r.stdout[-600:], r.stderr[-1500:] if r.returncode else "")
    return Path(f"/tmp/{name}.json").read_text(encoding="utf-8") if r.returncode == 0 else ""


@app.local_entrypoint()
def main():
    out = Path(__file__).parent / "out"
    for name, text in zip(ARMS, score.map(list(ARMS))):
        if text:
            (out / f"{name}-v12.json").write_text(text, encoding="utf-8")
            print("saved", name, json.loads(text).get("ppl"))
        else:
            print("FAILED", name)
