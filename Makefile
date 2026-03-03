APP_NAME=product-bg-remover
PORT=8000
PYTHON?=python3
VENV?=.venv

.PHONY: help build run stop logs shell install dev

help:
	@echo "Available commands:"
	@echo "  make build   - Build Docker image"
	@echo "  make run     - Run container"
	@echo "  make stop    - Stop and remove container"
	@echo "  make logs    - Show container logs"
	@echo "  make shell   - Open shell in running container"
	@echo "  make install - Create venv and install dependencies"
	@echo "  make dev     - Run app locally with uvicorn"

build:
	docker build -t $(APP_NAME):latest .

run:
	docker run -d --name $(APP_NAME) -p $(PORT):8000 $(APP_NAME):latest

stop:
	-docker stop $(APP_NAME)
	-docker rm $(APP_NAME)

logs:
	docker logs -f $(APP_NAME)

shell:
	docker exec -it $(APP_NAME) /bin/bash

install:
	$(PYTHON) -m venv $(VENV)
	$(VENV)/bin/pip install -r requirements.txt

dev:
	@if [ -x "$(VENV)/bin/python" ]; then \
		$(VENV)/bin/python -m uvicorn app:app --host 0.0.0.0 --port $(PORT) --reload; \
	else \
		$(PYTHON) -m uvicorn app:app --host 0.0.0.0 --port $(PORT) --reload; \
	fi
