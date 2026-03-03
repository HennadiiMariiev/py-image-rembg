# Product Image Background Remover API

Backend service that:
- accepts a product image (`jpeg`, `png`, `webp`, etc.)
- removes background using `rembg`
- centers the detected product with `PIL`
- returns transparent output as `png` or `webp`

## API

### `GET /health`
Simple health check.

### `POST /process?output_format=webp|png`
Multipart upload endpoint.

Form field:
- `file`: source image

Example:

```bash
curl -X POST "http://localhost:8000/process?output_format=webp" \
  -H "accept: image/webp" \
  -F "file=@/path/to/input.jpg" \
  --output processed.webp
```

PNG output:

```bash
curl -X POST "http://localhost:8000/process?output_format=png" \
  -H "accept: image/png" \
  -F "file=@/path/to/input.jpeg" \
  --output processed.png
```

## Quick Start (Docker)

```bash
make build
make run
```

Service URL: `http://localhost:8000`

Stop:

```bash
make stop
```

## Local Dev

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
make dev
```
