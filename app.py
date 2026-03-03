from __future__ import annotations

import io
import os
import sys
from functools import lru_cache
from pathlib import Path
from typing import Literal

import torch
import torch.nn.functional as F
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse
from PIL import Image
from torchvision import transforms

MODNET_REPO_PATH = Path(os.getenv("MODNET_REPO_PATH", "/opt/MODNet"))
MODNET_MODEL_PATH = Path(
    os.getenv(
        "MODNET_MODEL_PATH",
        "/models/modnet_photographic_portrait_matting.ckpt",
    )
)

if MODNET_REPO_PATH.exists():
    sys.path.insert(0, str(MODNET_REPO_PATH))

try:
    from src.models.modnet import MODNet
except Exception as exc:  # pragma: no cover
    MODNet = None
    MODNET_IMPORT_ERROR = exc
else:
    MODNET_IMPORT_ERROR = None

app = FastAPI(title="Product Image Background Remover", version="2.0.0")


def _resize_to_modnet_input(image: Image.Image, ref_size: int = 512) -> Image.Image:
    width, height = image.size
    target_w, target_h = width, height

    if max(width, height) < ref_size or min(width, height) > ref_size:
        if width >= height:
            target_w = ref_size
            target_h = int(height / width * ref_size)
        else:
            target_h = ref_size
            target_w = int(width / height * ref_size)

    target_w = max(32, target_w - target_w % 32)
    target_h = max(32, target_h - target_h % 32)

    if (target_w, target_h) != (width, height):
        return image.resize((target_w, target_h), Image.Resampling.LANCZOS)
    return image


@lru_cache(maxsize=1)
def get_model() -> tuple[MODNet, torch.device]:
    if MODNet is None:
        raise RuntimeError(f"MODNet import failed: {MODNET_IMPORT_ERROR}")

    if not MODNET_MODEL_PATH.exists():
        raise FileNotFoundError(
            f"MODNet checkpoint not found: {MODNET_MODEL_PATH}. "
            "Set MODNET_MODEL_PATH to a valid .ckpt file."
        )

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = MODNet(backbone_pretrained=False)

    checkpoint = torch.load(MODNET_MODEL_PATH, map_location=device)
    state_dict = checkpoint.get("state_dict", checkpoint)
    state_dict = {k.replace("module.", ""): v for k, v in state_dict.items()}

    model.load_state_dict(state_dict, strict=True)
    model.to(device)
    model.eval()
    return model, device


def _predict_alpha_mask(rgb_image: Image.Image) -> Image.Image:
    model, device = get_model()
    original_w, original_h = rgb_image.size

    resized = _resize_to_modnet_input(rgb_image)

    tensor = transforms.Compose(
        [
            transforms.ToTensor(),
            transforms.Normalize((0.5, 0.5, 0.5), (0.5, 0.5, 0.5)),
        ]
    )(resized).unsqueeze(0)
    tensor = tensor.to(device)

    with torch.no_grad():
        _, _, matte = model(tensor, True)
        matte = F.interpolate(
            matte,
            size=(original_h, original_w),
            mode="bilinear",
            align_corners=False,
        )

    alpha = (matte[0, 0].clamp(0, 1).cpu().numpy() * 255).astype("uint8")
    return Image.fromarray(alpha, mode="L")


def _center_product(rgba_image: Image.Image) -> Image.Image:
    bbox = rgba_image.getbbox()
    if bbox is None:
        raise HTTPException(status_code=422, detail="Could not detect product in image")

    product = rgba_image.crop(bbox)
    canvas_w, canvas_h = rgba_image.size
    product_w, product_h = product.size

    scale = min(canvas_w / product_w, canvas_h / product_h, 1.0)
    if scale < 1.0:
        resized = (
            max(1, int(product_w * scale)),
            max(1, int(product_h * scale)),
        )
        product = product.resize(resized, Image.Resampling.LANCZOS)
        product_w, product_h = product.size

    canvas = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    paste_x = (canvas_w - product_w) // 2
    paste_y = (canvas_h - product_h) // 2
    canvas.paste(product, (paste_x, paste_y), product)
    return canvas


@app.get("/health")
def health() -> dict[str, str]:
    _, device = get_model()
    return {"status": "ok", "model": "MODNet", "device": str(device)}


@app.post("/process")
async def process_image(
    file: UploadFile = File(...),
    output_format: Literal["png", "webp"] = Query("webp"),
) -> StreamingResponse:
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Uploaded file must be an image")

    raw_input = await file.read()
    if not raw_input:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    try:
        rgb = Image.open(io.BytesIO(raw_input)).convert("RGB")
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Failed to decode image") from exc

    try:
        alpha_mask = _predict_alpha_mask(rgb)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"MODNet processing failed: {exc}") from exc

    rgba = rgb.convert("RGBA")
    rgba.putalpha(alpha_mask)
    centered = _center_product(rgba)

    out = io.BytesIO()
    if output_format == "png":
        centered.save(out, format="PNG", optimize=True)
        media_type = "image/png"
        filename = "processed.png"
    else:
        centered.save(out, format="WEBP", lossless=True, quality=95, method=6)
        media_type = "image/webp"
        filename = "processed.webp"

    out.seek(0)
    return StreamingResponse(
        out,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
