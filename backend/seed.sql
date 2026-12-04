-- Vinyl Vault — database schema + seed data
-- Applied automatically on first run (app.init_db) and safe to re-run:
-- each row is inserted only if it is not already present.

CREATE TABLE IF NOT EXISTS albums (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    title    TEXT    NOT NULL,
    artist   TEXT    NOT NULL,
    year     INTEGER NOT NULL CHECK (year BETWEEN 1900 AND 2100),
    genre    TEXT    NOT NULL DEFAULT 'Unknown',
    rating   INTEGER NOT NULL DEFAULT 0 CHECK (rating BETWEEN 0 AND 5),
    notes    TEXT    NOT NULL DEFAULT '',
    created_at TEXT  NOT NULL DEFAULT (CURRENT_TIMESTAMP)
);

INSERT INTO albums (title, artist, year, genre, rating, notes)
SELECT 'Kind of Blue', 'Miles Davis', 1959, 'Jazz', 5,
       'The definitive modal jazz record. Blue vinyl edition.'
WHERE NOT EXISTS (SELECT 1 FROM albums WHERE title = 'Kind of Blue');

INSERT INTO albums (title, artist, year, genre, rating, notes)
SELECT 'Abbey Road', 'The Beatles', 1969, 'Rock', 5, ''
WHERE NOT EXISTS (SELECT 1 FROM albums WHERE title = 'Abbey Road');

INSERT INTO albums (title, artist, year, genre, rating, notes)
SELECT 'Random Access Memories', 'Daft Punk', 2013, 'Electronic', 5,
       'Disco revival masterpiece.'
WHERE NOT EXISTS (SELECT 1 FROM albums WHERE title = 'Random Access Memories');

INSERT INTO albums (title, artist, year, genre, rating, notes)
SELECT 'Blue Train', 'John Coltrane', 1958, 'Jazz', 5, ''
WHERE NOT EXISTS (SELECT 1 FROM albums WHERE title = 'Blue Train');

INSERT INTO albums (title, artist, year, genre, rating, notes)
SELECT 'Rumours', 'Fleetwood Mac', 1977, 'Rock', 4, ''
WHERE NOT EXISTS (SELECT 1 FROM albums WHERE title = 'Rumours');

INSERT INTO albums (title, artist, year, genre, rating, notes)
SELECT 'Hunky Dory', 'David Bowie', 1971, 'Rock', 5, ''
WHERE NOT EXISTS (SELECT 1 FROM albums WHERE title = 'Hunky Dory');

INSERT INTO albums (title, artist, year, genre, rating, notes)
SELECT 'Innervisions', 'Stevie Wonder', 1973, 'Soul', 5, ''
WHERE NOT EXISTS (SELECT 1 FROM albums WHERE title = 'Innervisions');

INSERT INTO albums (title, artist, year, genre, rating, notes)
SELECT 'The Dark Side of the Moon', 'Pink Floyd', 1973, 'Rock', 5,
       'Original 1973 press with the prism poster.'
WHERE NOT EXISTS (SELECT 1 FROM albums WHERE title = 'The Dark Side of the Moon');

INSERT INTO albums (title, artist, year, genre, rating, notes)
SELECT 'Selected Ambient Works 85-92', 'Aphex Twin', 1992, 'Electronic', 4, ''
WHERE NOT EXISTS (SELECT 1 FROM albums WHERE title = 'Selected Ambient Works 85-92');

INSERT INTO albums (title, artist, year, genre, rating, notes)
SELECT 'Grace', 'Jeff Buckley', 1994, 'Alternative', 5, ''
WHERE NOT EXISTS (SELECT 1 FROM albums WHERE title = 'Grace');

INSERT INTO albums (title, artist, year, genre, rating, notes)
SELECT 'Back to Black', 'Amy Winehouse', 2006, 'Soul', 4, ''
WHERE NOT EXISTS (SELECT 1 FROM albums WHERE title = 'Back to Black');

INSERT INTO albums (title, artist, year, genre, rating, notes)
SELECT 'Awaken, My Love!', 'Childish Gambino', 2016, 'Funk', 4, ''
WHERE NOT EXISTS (SELECT 1 FROM albums WHERE title = 'Awaken, My Love!');
