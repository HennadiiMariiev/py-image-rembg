FROM nvidia/cuda:12.4.1-cudnn-runtime-ubuntu22.04

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    MODNET_REPO_PATH=/opt/MODNet \
    MODNET_MODEL_PATH=/models/modnet_photographic_portrait_matting.ckpt \
    PYTHONPATH=/opt/MODNet

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        python3 \
        python3-pip \
        python3-dev \
        git \
        wget \
        ca-certificates \
        libgl1 \
        libglib2.0-0 \
    && ln -sf /usr/bin/python3 /usr/bin/python \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN python -m pip install --upgrade pip \
    && python -m pip install --index-url https://download.pytorch.org/whl/cu121 \
        torch==2.5.1 torchvision==0.20.1 \
    && python -m pip install -r requirements.txt \
    && python -m pip install gdown==5.2.0

RUN git clone --depth=1 https://github.com/ZHKKKe/MODNet.git /opt/MODNet \
    && mkdir -p /models \
    && gdown --fuzzy --id 1mcr7ALciuAsHCpLnrtG_eop5-EYhbCmz \
        -O /models/modnet_photographic_portrait_matting.ckpt

COPY app.py .

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
