from __future__ import annotations

import io
from typing import Literal

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse
from PIL import Image
from rembg import remove

app = FastAPI(title="Product Image Background Remover", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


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
        original = Image.open(io.BytesIO(raw_input)).convert("RGBA")
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Failed to decode image") from exc

    try:
        removed_bytes = remove(raw_input)
        no_bg = Image.open(io.BytesIO(removed_bytes)).convert("RGBA")
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Background removal failed") from exc

    bbox = no_bg.getbbox()
    if bbox is None:
        raise HTTPException(status_code=422, detail="Could not detect product in image")

    product = no_bg.crop(bbox)

    canvas_w, canvas_h = original.size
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

    out = io.BytesIO()
    if output_format == "png":
        canvas.save(out, format="PNG", optimize=True)
        media_type = "image/png"
        filename = "processed.png"
    else:
        canvas.save(out, format="WEBP", lossless=True, quality=95, method=6)
        media_type = "image/webp"
        filename = "processed.webp"

    out.seek(0)
    return StreamingResponse(
        out,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
