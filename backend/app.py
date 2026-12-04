"""
Vinyl Vault — Backend API
MIS2001 Individual Assignment 3

A Flask REST API managing a personal vinyl record collection.

Database layer:
  - SQLite by default (zero-setup local development, backend/vinyl_vault.db)
  - PostgreSQL when DATABASE_URL is set (used by docker-compose, where the
    database runs in its own dedicated container)

The frontend (../frontend) is served as static files for simple local
deployment; in the containerized setup it is served by nginx instead
(see ../frontend/Dockerfile and ../docker-compose.yml).
"""

import os
import sqlite3
import time

from flask import Flask, g, jsonify, request, send_from_directory

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(os.path.dirname(BASE_DIR), "frontend")
DB_PATH = os.path.join(BASE_DIR, "vinyl_vault.db")
SEED_PATH = os.path.join(BASE_DIR, "seed.sql")

# ---------------------------------------------------------------------------
# Database configuration — SQLite (default) or PostgreSQL (DATABASE_URL)
# ---------------------------------------------------------------------------
DATABASE_URL = os.environ.get("DATABASE_URL", "")
USE_PG = DATABASE_URL.startswith("postgres")
PH = "%s" if USE_PG else "?"          # parameter placeholder
LIKE = "ILIKE" if USE_PG else "LIKE"  # case-insensitive match

app = Flask(__name__, static_folder=None)


def pg_connect():
    import psycopg2
    import psycopg2.extras

    return psycopg2.connect(
        DATABASE_URL, cursor_factory=psycopg2.extras.RealDictCursor
    )


def db_connect():
    return pg_connect() if USE_PG else sqlite3.connect(DB_PATH)


def get_db():
    if "db" not in g:
        g.db = db_connect()
        if not USE_PG:
            g.db.row_factory = sqlite3.Row
            g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def run(sql, params=(), fetch=False, commit=False):
    """Small helper: same call style for SQLite and PostgreSQL."""
    cur = get_db().cursor()
    cur.execute(sql, params)
    if commit:
        get_db().commit()
    if fetch:
        return [dict(r) for r in cur.fetchall()]
    return cur


def init_db(retries=0, delay=2):
    """Create the schema and apply the (idempotent) seed data."""
    with open(SEED_PATH, "r", encoding="utf-8") as f:
        statements = [s.strip() for s in f.read().split(";") if s.strip()]

    for attempt in range(retries + 1):
        try:
            conn = db_connect()
            cur = conn.cursor()
            for stmt in statements:
                if USE_PG:
                    # seed.sql is written in portable SQL; AUTOINCREMENT is
                    # the only SQLite-specific keyword in it.
                    stmt = stmt.replace(
                        "INTEGER PRIMARY KEY AUTOINCREMENT", "SERIAL PRIMARY KEY"
                    )
                cur.execute(stmt)
            conn.commit()
            conn.close()
            return
        except Exception:
            if attempt == retries:
                raise
            time.sleep(delay)


# Apply the schema/seed at import time (works for `python app.py` and gunicorn).
# When using PostgreSQL we retry while the db container becomes ready.
init_db(retries=10 if USE_PG else 0)


# ---------------------------------------------------------------------------
# Static frontend (used for the non-Docker local deployment)
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/<path:path>")
def static_files(path):
    return send_from_directory(FRONTEND_DIR, path)


# ---------------------------------------------------------------------------
# Health check (used by Docker healthchecks and later by CI)
# ---------------------------------------------------------------------------
@app.route("/api/health")
def health():
    run("SELECT 1", fetch=True)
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
        "artist": "lower(artist) ASC",
        "title": "lower(title) ASC",
        "year": "year ASC",
        "rating": "rating DESC",
        "recent": "id DESC",
    }
    order_by = allowed_sorts.get(sort, allowed_sorts["artist"])

    sql = "SELECT * FROM albums WHERE 1=1"
    params = []
    if query:
        sql += f" AND (title {LIKE} {PH} OR artist {LIKE} {PH})"
        params += [f"%{query}%", f"%{query}%"]
    if genre:
        sql += f" AND genre = {PH}"
        params.append(genre)
    sql += f" ORDER BY {order_by}"

    return jsonify(run(sql, params, fetch=True))


@app.route("/api/albums/<int:album_id>", methods=["GET"])
def get_album(album_id):
    rows = run(
        f"SELECT * FROM albums WHERE id = {PH}", (album_id,), fetch=True
    )
    if not rows:
        return jsonify({"error": "Album not found"}), 404
    return jsonify(rows[0])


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

    if USE_PG:
        cur = run(
            f"INSERT INTO albums (title, artist, year, genre, rating, notes) "
            f"VALUES ({PH}, {PH}, {PH}, {PH}, {PH}, {PH}) RETURNING id",
            (
                title,
                artist,
                year,
                (data.get("genre") or "Unknown").strip(),
                rating,
                (data.get("notes") or "").strip(),
            ),
            commit=True,
        )
        new_id = cur.fetchone()["id"]
        album = run(f"SELECT * FROM albums WHERE id = {PH}", (new_id,), fetch=True)[0]
    else:
        cur = run(
            f"INSERT INTO albums (title, artist, year, genre, rating, notes) "
            f"VALUES ({PH}, {PH}, {PH}, {PH}, {PH}, {PH})",
            (
                title,
                artist,
                year,
                (data.get("genre") or "Unknown").strip(),
                rating,
                (data.get("notes") or "").strip(),
            ),
            commit=True,
        )
        album = run(
            "SELECT * FROM albums WHERE id = ?", (cur.lastrowid,), fetch=True
        )[0]

    return jsonify(album), 201


@app.route("/api/albums/<int:album_id>", methods=["PUT", "PATCH"])
def update_album(album_id):
    data = request.get_json(silent=True) or {}

    if not run(f"SELECT id FROM albums WHERE id = {PH}", (album_id,), fetch=True):
        return jsonify({"error": "Album not found"}), 404

    if "rating" in data:
        try:
            rating = int(data["rating"])
        except (TypeError, ValueError):
            return jsonify({"error": "'rating' must be an integer"}), 400
        if not (0 <= rating <= 5):
            return jsonify({"error": "'rating' must be between 0 and 5"}), 400
        run(
            f"UPDATE albums SET rating = {PH} WHERE id = {PH}",
            (rating, album_id),
            commit=True,
        )

    if "notes" in data:
        run(
            f"UPDATE albums SET notes = {PH} WHERE id = {PH}",
            ((data.get("notes") or "").strip(), album_id),
            commit=True,
        )

    return jsonify(
        run(f"SELECT * FROM albums WHERE id = {PH}", (album_id,), fetch=True)[0]
    )


@app.route("/api/albums/<int:album_id>", methods=["DELETE"])
def delete_album(album_id):
    cur = run(f"DELETE FROM albums WHERE id = {PH}", (album_id,), commit=True)
    if cur.rowcount == 0:
        return jsonify({"error": "Album not found"}), 404
    return jsonify({"deleted": album_id})


# ---------------------------------------------------------------------------
# Stats endpoint (power the dashboard)
# ---------------------------------------------------------------------------
@app.route("/api/stats")
def stats():
    total = run("SELECT COUNT(*) AS n FROM albums", fetch=True)[0]["n"]
    avg = run("SELECT AVG(rating) AS a FROM albums", fetch=True)[0]["a"]
    decades = run(
        "SELECT (year / 10) * 10 AS decade, COUNT(*) AS count "
        "FROM albums WHERE year > 0 GROUP BY decade ORDER BY decade",
        fetch=True,
    )
    genres = run(
        "SELECT genre, COUNT(*) AS count FROM albums GROUP BY genre "
        "ORDER BY count DESC LIMIT 6",
        fetch=True,
    )
    top = run(
        "SELECT title, artist, rating FROM albums "
        "ORDER BY rating DESC, year ASC LIMIT 5",
        fetch=True,
    )

    # COUNT/AVG come back as Decimal/numeric on PostgreSQL
    total = int(total)
    avg = float(avg) if avg is not None else 0
    for row in decades + genres + top:
        if "count" in row:
            row["count"] = int(row["count"])
        if "rating" in row and row["rating"] is not None:
            row["rating"] = int(row["rating"])

    return jsonify(
        {
            "total_albums": total,
            "average_rating": round(avg, 2),
            "by_decade": decades,
            "by_genre": genres,
            "top_rated": top,
        }
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=os.environ.get("FLASK_DEBUG") == "1")
