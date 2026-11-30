# Hani 3D Studio (PrintHub), runs on your own Windows PC

| Tool | Needs |
|---|---|
| **Image to Lithophane** | Nothing special. No GPU, no internet. |
| **Image to 3D** | The 3D engine **Hunyuan3D-2mini** (installed once) and an NVIDIA card, works on 6 GB. |
| **Text to 3D** | Same engine. The text is first turned into an image with free online services (no key). |

Hunyuan3D-2mini replaces the older engines. It makes the **shape only** (no colours), which is all a 3D print needs.

## Install (once)
1. Double-click **`install_3d_engine.bat`** (15 to 30 minutes, about 6 GB, internet needed).
   It installs Python 3.11 if missing, PyTorch for your NVIDIA card, the Hunyuan3D-2 code, the libraries and the AI model files.
2. Double-click **`start.bat`**. The browser opens at http://127.0.0.1:8000.

After the model files are downloaded, `start.bat` runs the engine **offline**. Only the image step of Text to 3D needs internet.
Lithophane alone: `pip install -r backend\requirements.txt`, then `start.bat`.

## Using it
- **Image to 3D:** upload a photo of ONE object (plain background is best), press **Create 3D model**.
- **Text to 3D:** type a description (English is best; Arabic is translated) and press **Generate 3D model**. It draws an image, then builds the model.
- If the model looks lying down, use the rotation sliders, or set `H3D_ROTATE_X` to `-90` or `0`.

## Settings (optional, environment variables)
| Variable | Default | Meaning |
|---|---|---|
| `H3D_TURBO` | 0 | `1` = much faster turbo weights, a little less detail. Needs internet once to download them. |
| `H3D_STEPS` | 30 (5 with turbo) | Quality steps. |
| `H3D_OCTREE` | 256 | Mesh detail. If you get "ran out of memory", use 192 or 160. |
| `H3D_ROTATE_X` | 90 | Orientation fix (the engine's models are Y-up, STL is Z-up). |
| `MAX_FACES` | 200000 | Triangle limit of the STL. |
| `PRINT_SIZE_MM` | 80 | Longest side of the model. |
| `SEED` | 42 | Change it for a different result from the same image. |

PowerShell example: `$env:H3D_OCTREE="192"` then `.\start.bat`.

## Licence (read before selling models)
Hunyuan3D 2.0 uses the **Tencent Hunyuan 3D 2.0 Community License**: it does **not** apply in the EU, UK and South Korea,
it forbids using the **output** outside the allowed territory, it needs a separate licence above 1 million monthly users,
and it has an Acceptable Use Policy. See `Hunyuan3D-2\LICENSE` after installing. This is not legal advice.

## Notes
- I could not run the real Hunyuan3D-2mini model where I built this (no GPU). The code that loads and calls it, the cleanup and the pages
  were tested against a stand-in with the same function names and arguments, so the first real run may need a small fix.
- Python 3.15 is too new for PyTorch. The installer creates its own Python 3.11 environment (`venv3d`); `start.bat` uses it automatically.
