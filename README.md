# Product Image Background Remover API (MODNet + Torch GPU)

Backend service that:
- accepts a product image (`jpeg`, `png`, `webp`, etc.)
- removes background using `MODNet` (PyTorch)
- uses CUDA GPU when available
- centers the detected product with `Pillow`
- returns transparent output as `png` or `webp`

## API

### `GET /health`
Returns service and model status (`model=MODNet`, `device=cuda|cpu`).

### `POST /process?output_format=webp|png`
Multipart upload endpoint.

Form field:
- `file`: source image

Example (`webp`):

```bash
curl -X POST "http://localhost:8000/process?output_format=webp" \
  -H "accept: image/webp" \
  -F "file=@/path/to/input.jpg" \
  --output processed.webp
```

Example (`png`):

```bash
curl -X POST "http://localhost:8000/process?output_format=png" \
  -H "accept: image/png" \
  -F "file=@/path/to/input.jpeg" \
  --output processed.png
```

## Quick Start (Docker GPU)

Requirements:
- Docker
- NVIDIA Container Toolkit (for `--gpus all`)

Run:

```bash
make build
make run
```

Service URL: `http://localhost:8000`

Stop:

```bash
make stop
```

## CPU fallback

```bash
make build
make run-cpu
```

## Notes

- Docker image clones `ZHKKKe/MODNet` and downloads `modnet_photographic_portrait_matting.ckpt` from the official MODNet Google Drive file during build (`gdown`).
- You can override model path with `MODNET_MODEL_PATH` env var.
