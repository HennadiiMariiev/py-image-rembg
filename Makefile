APP_NAME=product-bg-remover
PORT=8000
PYTHON?=python3
VENV?=.venv

.PHONY: help build run run-cpu stop logs shell install dev

help:
	@echo "Available commands:"
	@echo "  make build    - Build Docker image (MODNet + Torch GPU)"
	@echo "  make run      - Run container with GPU (--gpus all)"
	@echo "  make run-cpu  - Run container without GPU"
	@echo "  make stop     - Stop and remove container"
	@echo "  make logs     - Show container logs"
	@echo "  make shell    - Open shell in running container"
	@echo "  make install  - Create venv and install dependencies (local)"
	@echo "  make dev      - Run app locally with uvicorn"

build:
	docker build -t $(APP_NAME):latest .

run:
	docker run -d --name $(APP_NAME) --gpus all -p $(PORT):8000 $(APP_NAME):latest

run-cpu:
	docker run -d --name $(APP_NAME) -p $(PORT):8000 $(APP_NAME):latest

stop:
	-docker stop $(APP_NAME)
	-docker rm $(APP_NAME)

logs:
	docker logs -f $(APP_NAME)

shell:
	docker exec -it $(APP_NAME) /bin/bash

install:
	@$(PYTHON) -c "import ensurepip" >/dev/null 2>&1 || (echo "python venv support is missing. Install python3.12-venv, then rerun make install." && exit 1)
	$(PYTHON) -m venv $(VENV)
	$(VENV)/bin/python -m pip install --upgrade pip
	$(VENV)/bin/python -m pip install -r requirements.txt
	@echo "Local setup complete. For GPU torch locally, install CUDA-compatible torch wheels for your host."

dev:
	@if [ -x "$(VENV)/bin/python" ]; then \
		$(VENV)/bin/python -m uvicorn app:app --host 0.0.0.0 --port $(PORT) --reload; \
	else \
		$(PYTHON) -m uvicorn app:app --host 0.0.0.0 --port $(PORT) --reload; \
	fi
