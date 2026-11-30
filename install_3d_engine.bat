@echo off
setlocal
cd /d "%~dp0"
echo ==================================================================
echo  Hani 3D Studio: installing the 3D engine (Hunyuan3D-2mini)
echo  for Image to 3D and Text to 3D. Works on a 6 GB NVIDIA card.
echo  Needs internet once. About 6 GB of downloads, 15 to 30 minutes.
echo  Your NVIDIA graphics driver should be up to date.
echo ==================================================================
echo.

py -3.11 --version >nul 2>&1
if errorlevel 1 (
  echo Python 3.11 was not found. Trying to install it with winget...
  winget install -e --id Python.Python.3.11 --accept-package-agreements --accept-source-agreements
  py -3.11 --version >nul 2>&1
  if errorlevel 1 (
    echo.
    echo Please install Python 3.11 from https://www.python.org/downloads/release/python-3119/
    echo Tick "Add python.exe to PATH" in the installer, then run this file again.
    pause
    exit /b 1
  )
)

if not exist venv3d (
  echo Creating the Python 3.11 environment...
  py -3.11 -m venv venv3d || goto :fail
)
set PY=venv3d\Scripts\python.exe
%PY% -m pip install --upgrade pip || goto :fail

echo.
echo [1/4] PyTorch with CUDA support...
%PY% -m pip install torch==2.3.1 torchvision==0.18.1 --index-url https://download.pytorch.org/whl/cu121 || goto :fail

echo.
echo [2/4] Hunyuan3D-2 code...
if not exist Hunyuan3D-2 (
  curl -L -o Hunyuan3D-2.zip https://codeload.github.com/Tencent-Hunyuan/Hunyuan3D-2/zip/refs/heads/main || goto :fail
  tar -xf Hunyuan3D-2.zip || goto :fail
  ren Hunyuan3D-2-main Hunyuan3D-2
  del Hunyuan3D-2.zip
)

echo.
echo [3/4] Libraries...
%PY% -m pip install "numpy<2" diffusers==0.30.3 transformers==4.46.3 huggingface-hub==0.30.2 accelerate==1.1.1 safetensors einops opencv-python-headless scikit-image trimesh pymeshlab==2023.12.post2 pyyaml tqdm rembg onnxruntime pillow fastapi uvicorn python-multipart httpx || goto :fail

echo.
echo [4/4] Downloading the AI model files (about 3 GB)...
%PY% download_models.py
if errorlevel 1 (
  echo.
  echo The model download did not finish. This is not fatal: the app will download them on the first use.
  echo Make sure the internet is on the first time you use Image to 3D.
)

echo.
echo ==================================================================
echo  Done. Start the app with start.bat
echo  After the models are downloaded, Image to 3D works without internet.
echo ==================================================================
pause
exit /b 0

:fail
echo.
echo Something failed. Copy the red text above and send it to Claude.
pause
exit /b 1
