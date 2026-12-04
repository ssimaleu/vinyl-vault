# 🎵 Vinyl Vault

A personal vinyl record collection manager — built for **MIS2001 Individual Assignment 3 (Step 1)**.

Spin, collect and rate records. The app demonstrates a clean separation between:

| Layer    | Technology              | Location     |
|----------|------------------------|--------------|
| Frontend | HTML + CSS + Vanilla JS | `frontend/`  |
| Backend  | Python Flask (REST API) | `backend/`   |
| Database | SQLite (`vinyl_vault.db`)| `backend/`   |

## ✨ Features

- Browse the record collection as cards (title, artist, year, genre, rating, notes)
- Full CRUD: **add**, **rate** (0–5 stars) and **remove** records
- Live **search** by title/artist + **genre filter chips** + sorting options
- **Stats dashboard**: totals, average rating, collection by decade, top genres

## 🗂 Project structure

```
vinyl-vault/
├── backend/
│   ├── app.py           # Flask app: REST API + serves the frontend
│   ├── seed.sql         # Schema + seed data (applied on first run)
│   └── requirements.txt # Python dependencies
└── frontend/
    ├── index.html       # Single-page UI
    ├── style.css
    └── app.js           # Fetches /api/* endpoints
```

The backend exposes the REST API under `/api/*` and serves the static
frontend, so everything runs from **one local server**:

```
GET    /api/health          health check
GET    /api/albums          list (supports ?q= &genre= &sort=)
POST   /api/albums          create
GET    /api/albums/<id>     read one
PUT    /api/albums/<id>     update (rating, notes)
DELETE /api/albums/<id>     delete
GET    /api/stats           dashboard statistics
```

## 🚀 Local deployment

Prerequisites: **Python 3.9+** and `pip`.

```bash
# 1. Install dependencies
cd backend
pip install -r requirements.txt

# 2. Run the server
python app.py
```

Open **http://localhost:5000** in your browser.

The SQLite database (`backend/vinyl_vault.db`) is created automatically on
first run and seeded with a starter collection. No other special settings
are required.

To run on a custom port:

```bash
PORT=8080 python app.py
```

## 🧪 Quick API test

```bash
curl http://localhost:5000/api/health
curl http://localhost:5000/api/albums
curl -X POST http://localhost:5000/api/albums \
  -H "Content-Type: application/json" \
  -d '{"title":"Thriller","artist":"Michael Jackson","year":1982,"genre":"Pop","rating":5}'
```
