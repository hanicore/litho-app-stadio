import io
import mimetypes
import os
import random
import re
import sys
import traceback
import urllib.parse
import uuid
from pathlib import Path

import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps
from pydantic import BaseModel

mimetypes.add_type("text/javascript", ".js")  # Windows can map .js wrongly; modules need this
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent / "Hunyuan3D-2"))  # the Hunyuan3D-2 code folder next to this project (see README.md)
from lithophane_core import generate_lithophane  # noqa: E402

OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)
MAX_UPLOAD = 8 * 1024 * 1024  # 8MB
PRINT_SIZE_MM = float(os.environ.get("PRINT_SIZE_MM", "80"))  # longest side of the printed model

# ---- 3D engine: Tencent Hunyuan3D-2mini (shape only). It runs on a 6 GB NVIDIA card. ----
H3D_MODEL = os.environ.get("H3D_MODEL", "tencent/Hunyuan3D-2mini")  # or a local folder, for offline use
H3D_TURBO = os.environ.get("H3D_TURBO", "0") == "1"  # 1 = faster "turbo" weights (about 5 steps), a little less detail
H3D_SUBFOLDER = os.environ.get("H3D_SUBFOLDER", "hunyuan3d-dit-v2-mini-turbo" if H3D_TURBO else "hunyuan3d-dit-v2-mini")
H3D_STEPS = int(os.environ.get("H3D_STEPS", "5" if H3D_TURBO else "30"))
H3D_GUIDANCE = float(os.environ.get("H3D_GUIDANCE", "5.0"))
H3D_OCTREE = int(os.environ.get("H3D_OCTREE", "256"))  # mesh detail; lower it (192) if the card runs out of memory
H3D_CHUNKS = int(os.environ.get("H3D_CHUNKS", "8000"))  # small = less GPU memory while decoding
H3D_ROTATE_X = float(os.environ.get("H3D_ROTATE_X", "90"))  # the model comes out Y-up, STL wants Z-up
MAX_FACES = int(os.environ.get("MAX_FACES", "200000"))  # triangle limit of the STL
SEED = int(os.environ.get("SEED", "42"))

# ---- Text -> image step of Text to 3D (Cloudflare if you set keys, otherwise free services without a key) ----
CF_ACCOUNT_ID = os.environ.get("CF_ACCOUNT_ID", "")
CF_API_TOKEN = os.environ.get("CF_API_TOKEN", "")
# Free services used when no Cloudflare keys are set (no account needed)
POLLINATIONS_URL = os.environ.get("POLLINATIONS_URL", "https://image.pollinations.ai/prompt")
MYMEMORY_URL = os.environ.get("MYMEMORY_URL", "https://api.mymemory.translated.net/get")
CF_IMAGE_MODEL = "@cf/bytedance/stable-diffusion-xl-lightning"
CF_TEXT_MODEL = "@cf/meta/llama-3.1-8b-instruct"

app = FastAPI(title="PrintHub")

@app.exception_handler(Exception)
async def unhandled(request, exc):
    traceback.print_exception(exc)
    return JSONResponse(status_code=500, content={"detail": f"Server error: {type(exc).__name__}: {str(exc)[:300]}"})


def need_httpx():
    try:
        import httpx
    except ImportError:
        raise HTTPException(503, "The package 'httpx' is missing. Run:  pip install httpx  then restart the server.")
    return httpx


_engine: dict = {}


def get_engine() -> dict:
    """Load Hunyuan3D-2mini on first use (it stays in GPU memory afterwards)."""
    if not _engine:
        try:
            import torch
            import trimesh
            from hy3dgen.rembg import BackgroundRemover
            from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline
        except ImportError as e:
            raise HTTPException(
                503, f"The 3D engine Hunyuan3D-2mini is not installed yet (missing: {e.name}). "
                     "Double-click install_3d_engine.bat once, then start the app with start.bat. Lithophane works without it.")
        if not torch.cuda.is_available():
            raise HTTPException(503, "The 3D engine needs an NVIDIA graphics card with CUDA, and none was found. Update the NVIDIA driver.")
        try:
            pipe = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained(
                H3D_MODEL, subfolder=H3D_SUBFOLDER, use_safetensors=True, device="cuda")
            if H3D_TURBO:
                pipe.enable_flashvdm(mc_algo="mc")
            remover = BackgroundRemover()
        except Exception as e:  # e.g. the first run needs internet to download the model files
            raise HTTPException(503, f"The 3D engine could not start: {type(e).__name__}: {str(e)[:200]}")
        _engine.update(torch=torch, trimesh=trimesh, pipe=pipe, rembg=remover)
    return _engine


def make_printable(mesh):
    """Clean the mesh for printing: Z-up, no specks, holes filled, centred, scaled to PRINT_SIZE_MM."""
    trimesh = get_engine()["trimesh"]
    try:  # official post-processing helpers (they need pymeshlab)
        from hy3dgen.shapegen import DegenerateFaceRemover, FaceReducer, FloaterRemover

        mesh = FloaterRemover()(mesh)
        mesh = DegenerateFaceRemover()(mesh)
        mesh = FaceReducer()(mesh, max_facenum=MAX_FACES)
    except Exception as e:
        print("post-processing skipped:", repr(e))
    if H3D_ROTATE_X:
        import numpy as _np
        mesh.apply_transform(trimesh.transformations.rotation_matrix(_np.radians(H3D_ROTATE_X), [1, 0, 0]))
    try:  # drop only tiny floating specks, keep every real part
        parts = mesh.split(only_watertight=False)
        if len(parts) > 1:
            big = max(len(p.faces) for p in parts)
            mesh = trimesh.util.concatenate([p for p in parts if len(p.faces) >= 0.1 * big])
    except Exception:
        pass
    mesh.merge_vertices()
    mesh.remove_unreferenced_vertices()
    trimesh.repair.fill_holes(mesh)
    trimesh.repair.fix_normals(mesh)
    mesh.apply_scale(PRINT_SIZE_MM / max(mesh.extents))
    mesh.apply_translation(-mesh.bounds.mean(axis=0))
    return mesh


def stl_from_bytes(raw: bytes) -> dict:
    """Photo -> print-ready STL with Hunyuan3D-2mini (shape only; colours are not needed for printing)."""
    eng = get_engine()
    try:
        image = Image.open(io.BytesIO(raw))
        image.load()
    except Exception:
        raise HTTPException(400, "Could not read the image, try PNG or JPG")
    torch = eng["torch"]
    try:
        has_alpha = image.mode == "RGBA" and image.getchannel("A").getextrema()[0] < 255
        if not has_alpha:  # a normal photo: remove the background first, like the official app
            image = eng["rembg"](image.convert("RGB"))
        with torch.no_grad():
            mesh = eng["pipe"](
                image=image, num_inference_steps=H3D_STEPS, guidance_scale=H3D_GUIDANCE,
                generator=torch.Generator().manual_seed(SEED), octree_resolution=H3D_OCTREE, num_chunks=H3D_CHUNKS,
            )[0]
    except HTTPException:
        raise
    except torch.cuda.OutOfMemoryError:
        torch.cuda.empty_cache()
        raise HTTPException(503, "The graphics card ran out of memory. Set H3D_OCTREE=192 (or 160), close other programs that use the GPU, and try again.")
    finally:
        torch.cuda.empty_cache()
    mesh = make_printable(mesh)
    name = uuid.uuid4().hex[:12]
    mesh.export(OUT / f"{name}.stl")
    return {"stl_url": f"/files/{name}.stl", "faces": int(len(mesh.faces)), "watertight": bool(mesh.is_watertight)}


def cf_run(model: str, payload: dict):
    if not CF_ACCOUNT_ID or not CF_API_TOKEN:
        raise HTTPException(500, "CF_ACCOUNT_ID and CF_API_TOKEN are not set")
    httpx = need_httpx()
    url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT_ID}/ai/run/{model}"
    try:
        r = httpx.post(
            url, json=payload, timeout=120,
            headers={"Authorization": f"Bearer {CF_API_TOKEN}"},
        )
    except httpx.HTTPError:
        raise HTTPException(503, "No internet connection. Text to 3D needs internet; the other tools work offline.")
    if r.status_code != 200:
        raise HTTPException(502, "Image generation failed, try again in a moment")
    return r


def cf_ready() -> bool:
    return bool(CF_ACCOUNT_ID and CF_API_TOKEN)


def to_english(text: str) -> str:
    if text.isascii():
        return text
    if cf_ready():
        r = cf_run(CF_TEXT_MODEL, {"messages": [
            {"role": "system", "content": "Translate the user's description into a short English phrase describing ONE physical object. Output only the phrase."},
            {"role": "user", "content": text},
        ]})
        return r.json()["result"]["response"].strip()
    if any("\u0600" <= c <= "\u06ff" for c in text):  # Arabic: free MyMemory translation, no key
        httpx = need_httpx()
        try:
            d = httpx.get(MYMEMORY_URL, params={"q": text, "langpair": "ar|en"}, timeout=20).json()
            out = d["responseData"]["translatedText"]
            if str(d.get("responseStatus")) == "200" and out and "MYMEMORY" not in out.upper():
                return out
        except Exception:
            pass
        raise HTTPException(503, "Could not translate the Arabic text right now. Try again, or write the description in English.")
    return text  # other languages (for example Chinese) are passed through unchanged


def free_image(prompt: str) -> bytes:
    """Keyless text-to-image through the free Pollinations service."""
    httpx = need_httpx()
    url = f"{POLLINATIONS_URL}/{urllib.parse.quote(prompt)}"
    try:
        r = httpx.get(url, params={"width": 768, "height": 768, "nologo": "true", "seed": random.randint(1, 10**6)},
                      timeout=120, follow_redirects=True)
    except httpx.HTTPError:
        raise HTTPException(503, "Could not reach the free image service. Check your internet connection.")
    if r.status_code != 200 or not r.headers.get("content-type", "").startswith("image"):
        raise HTTPException(502, "The free image service is busy right now. Try again in a minute.")
    return r.content


class TextIn(BaseModel):
    description: str


class ImageIn(BaseModel):
    image_id: str


@app.post("/api/generate")
def generate(file: UploadFile = File(...)):
    raw = file.file.read()
    if len(raw) > MAX_UPLOAD:
        raise HTTPException(413, "Image is too large (max 8MB)")
    return stl_from_bytes(raw)


@app.post("/api/image-to-3d")
def image_to_3d(body: ImageIn):
    if not re.fullmatch(r"[0-9a-f]{12}", body.image_id):
        raise HTTPException(400, "Invalid image id")
    path = OUT / f"{body.image_id}.png"
    if not path.exists():
        raise HTTPException(404, "Image not found")
    return stl_from_bytes(path.read_bytes())


@app.post("/api/lithophane")
def lithophane(
    file: UploadFile = File(...),
    width_mm: float = Form(100),
    min_thickness_mm: float = Form(0.8),
    max_thickness_mm: float = Form(3.0),
    px_per_mm: float = Form(3),
    invert: bool = Form(False),
):
    raw = file.file.read()
    if len(raw) > MAX_UPLOAD:
        raise HTTPException(413, "Image is too large (max 8MB)")
    if not 20 <= width_mm <= 300:
        raise HTTPException(400, "Width must be between 20 and 300 mm")
    if not 1 <= px_per_mm <= 5:
        raise HTTPException(400, "Invalid quality value")
    try:
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB")
    except Exception:
        raise HTTPException(400, "Could not read the image, try PNG or JPG")
    height_mm = round(width_mm * img.height / img.width, 2)  # keep the photo's ratio
    if not 20 <= height_mm <= 400:
        raise HTTPException(400, "Image proportions are too extreme for a lithophane")

    name = uuid.uuid4().hex[:12]
    src = OUT / f"{name}_src.png"
    img.save(src)
    try:
        info = generate_lithophane(
            str(src), str(OUT / f"{name}.stl"),
            width_mm=width_mm, height_mm=height_mm, px_per_mm=px_per_mm,
            min_thickness_mm=min_thickness_mm, max_thickness_mm=max_thickness_mm,
            invert=invert,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))
    finally:
        src.unlink(missing_ok=True)
    hm = (np.clip(info["heightmap"], 0, 1) * 255).round().astype(np.uint8)
    Image.fromarray(hm, "L").save(OUT / f"{name}_h.png")  # used by the Lightbox preview
    return {"stl_url": f"/files/{name}.stl", "faces": info["faces"],
            "width_mm": width_mm, "height_mm": height_mm,
            "heightmap_url": f"/files/{name}_h.png",
            "min_thickness_mm": min_thickness_mm, "max_thickness_mm": max_thickness_mm}


@app.post("/api/text-to-image")
def text_to_image(body: TextIn):
    text = body.description.strip()
    if not 3 <= len(text) <= 300:
        raise HTTPException(400, "Write a description between 3 and 300 characters")
    english = to_english(text)
    prompt = (
        f"{english}, single object, centered, plain white background, "
        "soft studio lighting, simple solid shape, product render"
    )
    raw = cf_run(CF_IMAGE_MODEL, {"prompt": prompt, "num_steps": 8}).content if cf_ready() else free_image(prompt)
    image_id = uuid.uuid4().hex[:12]
    try:
        Image.open(io.BytesIO(raw)).convert("RGB").save(OUT / f"{image_id}.png")
    except Exception:
        raise HTTPException(502, "The image service returned something that is not an image")
    return {"image_id": image_id, "image_url": f"/files/{image_id}.png", "prompt": english}


app.mount("/files", StaticFiles(directory=OUT), name="files")
app.mount(
    "/", StaticFiles(directory=ROOT.parent / "frontend", html=True), name="web"
)
