"""
Vinyl Vault — Backend API
MIS2001 Individual Assignment 3 — Step 1

A Flask REST API backed by SQLite that manages a personal vinyl record
collection. The frontend (../frontend) is served as static files so the
whole application can be deployed on a local server with one command.
"""

import os
import sqlite3
from flask import Flask, g, jsonify, request, send_from_directory

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(os.path.dirname(BASE_DIR), "frontend")
DB_PATH = os.path.join(BASE_DIR, "vinyl_vault.db")
SEED_PATH = os.path.join(BASE_DIR, "seed.sql")

app = Flask(__name__, static_folder=None)


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create the schema and load seed data the first time the app runs."""
    with sqlite3.connect(DB_PATH) as conn:
        with open(SEED_PATH, "r", encoding="utf-8") as f:
            conn.executescript(f.read())
        conn.commit()


# ---------------------------------------------------------------------------
# Static frontend
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/<path:path>")
def static_files(path):
    return send_from_directory(FRONTEND_DIR, path)


# ---------------------------------------------------------------------------
# Health check (used later by CI / healthchecks)
# ---------------------------------------------------------------------------
@app.route("/api/health")
def health():
    db = get_db()
    db.execute("SELECT 1")
    return jsonify({"status": "ok", "app": "Vinyl Vault"})


# ---------------------------------------------------------------------------
# REST API — albums
# ---------------------------------------------------------------------------
@app.route("/api/albums", methods=["GET"])
def list_albums():
    query = request.args.get("q", "").strip()
    genre = request.args.get("genre", "").strip()
    sort = request.args.get("sort", "artist")

    allowed_sorts = {
        "artist": "artist COLLATE NOCASE ASC",
        "title": "title COLLATE NOCASE ASC",
        "year": "year ASC",
        "rating": "rating DESC",
        "recent": "id DESC",
    }
    order_by = allowed_sorts.get(sort, allowed_sorts["artist"])

    sql = "SELECT * FROM albums WHERE 1=1"
    params = []
    if query:
        sql += " AND (title LIKE ? OR artist LIKE ?)"
        params += [f"%{query}%", f"%{query}%"]
    if genre:
        sql += " AND genre = ?"
        params.append(genre)
    sql += f" ORDER BY {order_by}"

    rows = get_db().execute(sql, params).fetchall()
    return jsonify([dict(r) for r in rows])


@app.route("/api/albums/<int:album_id>", methods=["GET"])
def get_album(album_id):
    row = get_db().execute(
        "SELECT * FROM albums WHERE id = ?", (album_id,)
    ).fetchone()
    if row is None:
        return jsonify({"error": "Album not found"}), 404
    return jsonify(dict(row))


@app.route("/api/albums", methods=["POST"])
def create_album():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    artist = (data.get("artist") or "").strip()

    if not title or not artist:
        return jsonify({"error": "'title' and 'artist' are required"}), 400

    try:
        year = int(data.get("year") or 0)
        rating = int(data.get("rating") or 0)
    except (TypeError, ValueError):
        return jsonify({"error": "'year' and 'rating' must be integers"}), 400

    if not (1900 <= year <= 2100):
        return jsonify({"error": "'year' must be between 1900 and 2100"}), 400
    if not (0 <= rating <= 5):
        return jsonify({"error": "'rating' must be between 0 and 5"}), 400

    db = get_db()
    cur = db.execute(
        "INSERT INTO albums (title, artist, year, genre, rating, notes) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (
            title,
            artist,
            year,
            (data.get("genre") or "Unknown").strip(),
            rating,
            (data.get("notes") or "").strip(),
        ),
    )
    db.commit()
    album = get_db().execute(
        "SELECT * FROM albums WHERE id = ?", (cur.lastrowid,)
    ).fetchone()
    return jsonify(dict(album)), 201


@app.route("/api/albums/<int:album_id>", methods=["PUT", "PATCH"])
def update_album(album_id):
    data = request.get_json(silent=True) or {}
    db = get_db()

    existing = db.execute(
        "SELECT * FROM albums WHERE id = ?", (album_id,)
    ).fetchone()
    if existing is None:
        return jsonify({"error": "Album not found"}), 404

    if "rating" in data:
        try:
            rating = int(data["rating"])
        except (TypeError, ValueError):
            return jsonify({"error": "'rating' must be an integer"}), 400
        if not (0 <= rating <= 5):
            return jsonify({"error": "'rating' must be between 0 and 5"}), 400
        db.execute(
            "UPDATE albums SET rating = ? WHERE id = ?", (rating, album_id)
        )

    if "notes" in data:
        db.execute(
            "UPDATE albums SET notes = ? WHERE id = ?",
            ((data.get("notes") or "").strip(), album_id),
        )

    db.commit()
    row = db.execute(
        "SELECT * FROM albums WHERE id = ?", (album_id,)
    ).fetchone()
    return jsonify(dict(row))


@app.route("/api/albums/<int:album_id>", methods=["DELETE"])
def delete_album(album_id):
    db = get_db()
    cur = db.execute("DELETE FROM albums WHERE id = ?", (album_id,))
    db.commit()
    if cur.rowcount == 0:
        return jsonify({"error": "Album not found"}), 404
    return jsonify({"deleted": album_id})


# ---------------------------------------------------------------------------
# Stats endpoint (power the dashboard)
# ---------------------------------------------------------------------------
@app.route("/api/stats")
def stats():
    db = get_db()
    total = db.execute("SELECT COUNT(*) AS n FROM albums").fetchone()["n"]
    avg = db.execute("SELECT AVG(rating) AS a FROM albums").fetchone()["a"]
    decades = db.execute(
        "SELECT (year / 10) * 10 AS decade, COUNT(*) AS count "
        "FROM albums WHERE year > 0 GROUP BY decade ORDER BY decade"
    ).fetchall()
    genres = db.execute(
        "SELECT genre, COUNT(*) AS count FROM albums GROUP BY genre "
        "ORDER BY count DESC LIMIT 6"
    ).fetchall()
    top = db.execute(
        "SELECT title, artist, rating FROM albums "
        "ORDER BY rating DESC, year ASC LIMIT 5"
    ).fetchall()
    return jsonify(
        {
            "total_albums": total,
            "average_rating": round(avg, 2) if avg is not None else 0,
            "by_decade": [dict(r) for r in decades],
            "by_genre": [dict(r) for r in genres],
            "top_rated": [dict(r) for r in top],
        }
    )


if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
