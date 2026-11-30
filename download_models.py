"""Downloads the AI model files once, so the app can work offline afterwards.
Run by install_3d_engine.bat (you can also run it yourself with the venv3d Python)."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "Hunyuan3D-2"))
MODEL = os.environ.get("H3D_MODEL", "tencent/Hunyuan3D-2mini")

print("1/2  Background remover (rembg) ...")
from hy3dgen.rembg import BackgroundRemover

BackgroundRemover()

print("2/2  Hunyuan3D-2mini shape model (about 3 GB, please wait) ...")
from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline

Hunyuan3DDiTFlowMatchingPipeline.from_pretrained(
    MODEL, subfolder="hunyuan3d-dit-v2-mini", use_safetensors=True, device="cpu")

(ROOT / "models_ready.txt").write_text("ok")
print("Models are ready. The app can now work offline.")
