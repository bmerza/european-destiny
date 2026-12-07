.PHONY: help install server web build test clean

help:
	@echo "European Destiny"
	@echo "  make install   Install backend and frontend dependencies"
	@echo "  make server    Run the FastAPI backend with reload on :8000"
	@echo "  make web       Run the Vite dev server on :5173"
	@echo "  make build     Type-check and build the frontend into web/dist"
	@echo "  make test      Run the backend smoke test"
	@echo "  make clean     Remove build artifacts, caches and the local database"

install:
	cd server && python3 -m pip install -r requirements.txt
	cd web && npm install

server:
	cd server && python3 -m uvicorn app.main:app --reload --port 8000

web:
	cd web && npm run dev

build:
	cd web && npm run build

test:
	cd server && python3 test_smoke.py

clean:
	rm -rf server/data
	rm -rf web/dist
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
