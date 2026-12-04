# 🎵 Vinyl Vault

A personal vinyl record collection manager — log the albums you own, rate
them, and explore your collection by decade and genre.

Spin. Collect. Rate.

| Component | Technology                              | Location           |
|-----------|-----------------------------------------|--------------------|
| Frontend  | HTML + CSS + Vanilla JS served by nginx | `frontend/`        |
| Backend   | Python Flask REST API (gunicorn)        | `backend/`         |
| Database  | PostgreSQL container / SQLite locally   | `docker-compose.yml` / `backend/` |

## ✨ Features

- Browse the record collection as cards (title, artist, year, genre, rating, notes)
- Full CRUD: **add**, **rate** (0–5 stars) and **remove** records
- Live **search** by title/artist + **genre filter chips** + sorting options
- **Stats dashboard**: totals, average rating, collection by decade, top genres

## 🗂 Project structure

```
vinyl-vault/
├── backend/
│   ├── app.py           # Flask app: REST API (also serves the frontend in local mode)
│   ├── seed.sql         # Schema + seed data (portable SQL, applied on startup)
│   ├── requirements.txt
│   └── Dockerfile       # backend component image (python:3.12-slim + gunicorn)
├── frontend/
│   ├── index.html       # Single-page UI
│   ├── style.css
│   ├── app.js           # Fetches /api/* endpoints
│   ├── nginx.conf       # static serving + reverse proxy for /api
│   └── Dockerfile       # frontend component image (nginx:alpine)
└── docker-compose.yml   # orchestrates frontend + backend + postgres
```

The backend exposes the REST API under `/api/*`:

```
GET    /api/health          health check
GET    /api/albums          list (supports ?q= &genre= &sort=)
POST   /api/albums          create
GET    /api/albums/<id>     read one
PUT    /api/albums/<id>     update (rating, notes)
DELETE /api/albums/<id>     delete
GET    /api/stats           dashboard statistics
```

## 🐳 Option A — Run with Docker (full deployment)

Prerequisites: **Docker** with Docker Compose.

```bash
docker compose up --build
```

Then open **http://localhost:8080**.

This starts three separated containers:

| Container         | Role                                            |
|-------------------|-------------------------------------------------|
| `vinyl-frontend`  | nginx: serves the SPA, proxies `/api` → backend |
| `vinyl-backend`   | Flask API under gunicorn                        |
| `vinyl-db`        | PostgreSQL 16 with a persistent volume          |

Data persists in the `pgdata` volume. Stop everything with `docker compose down`
(add `-v` to also delete the database volume).

## 💻 Option B — Run locally without Docker (development)

Prerequisites: **Python 3.9+** and `pip`.

```bash
cd backend
pip install -r requirements.txt
python app.py
```

Open **http://localhost:5000**. In this mode the backend serves both the
API and the static frontend, and stores data in **SQLite**
(`backend/vinyl_vault.db`, created and seeded automatically on first run).

On macOS the port 5000 may be occupied by AirPlay Receiver; in that case:

```bash
PORT=8080 python app.py
```

You can also point the backend to an external PostgreSQL server:

```bash
DATABASE_URL=postgresql://user:password@host:5432/vinyl_vault python app.py
```

## ⚙️ CI/CD — GitHub Actions

| Workflow | Trigger | What it does |
|----------|---------|--------------|
| **CI** (`.github/workflows/ci.yml`) | every push & pull request | 1) runs the pytest API suite (`tests/`) · 2) builds both Docker images · 3) validates `docker-compose.yml` |
| **CD** (`.github/workflows/cd.yml`) | push to `main` (PR merged) / manual | builds & pushes the component images to **GitHub Container Registry** (`ghcr.io/<owner>/vinyl-vault-backend` & `-frontend`, tagged `latest` + commit SHA) |

The published images can be pulled directly:

```bash
docker pull ghcr.io/ssimaleu/vinyl-vault-backend:latest
docker pull ghcr.io/ssimaleu/vinyl-vault-frontend:latest
```

## 🧪 Quick API test

```bash
curl http://localhost:8080/api/health
curl http://localhost:8080/api/albums
curl -X POST http://localhost:8080/api/albums \
  -H "Content-Type: application/json" \
  -d '{"title":"SOS","artist":"SZA","year":2022,"genre":"R&B","rating":5}'
```
