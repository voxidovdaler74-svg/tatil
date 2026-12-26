import sqlite3
from pathlib import Path
from contextlib import contextmanager
from flask import current_app

SCHEMA = '''
CREATE TABLE IF NOT EXISTS students (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, name_key TEXT NOT NULL,
 grade INTEGER NOT NULL CHECK(grade IN (5,9)), section TEXT NOT NULL,
 device_hash TEXT NOT NULL, UNIQUE(name_key,grade,section)
);
CREATE TABLE IF NOT EXISTS tests (
 id INTEGER PRIMARY KEY, day TEXT NOT NULL, grade INTEGER NOT NULL CHECK(grade IN (5,9)),
 minutes INTEGER NOT NULL CHECK(minutes BETWEEN 1 AND 120), questions TEXT NOT NULL,
 UNIQUE(day,grade)
);
CREATE TABLE IF NOT EXISTS attempts (
 id TEXT PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES students(id),
 test_id INTEGER NOT NULL REFERENCES tests(id), day TEXT NOT NULL, grade INTEGER NOT NULL,
 official INTEGER NOT NULL CHECK(official IN (0,1)), started INTEGER NOT NULL,
 deadline INTEGER NOT NULL, questions TEXT NOT NULL, answers TEXT NOT NULL DEFAULT '{}',
 finished INTEGER, score INTEGER, elapsed INTEGER
);
CREATE UNIQUE INDEX IF NOT EXISTS one_official ON attempts(student_id,day) WHERE official=1;
CREATE UNIQUE INDEX IF NOT EXISTS one_active ON attempts(student_id) WHERE finished IS NULL;
CREATE INDEX IF NOT EXISTS ranking ON attempts(grade,day,official,finished);
CREATE TABLE IF NOT EXISTS login_limits (ip TEXT PRIMARY KEY, failures INTEGER NOT NULL, reset_at INTEGER NOT NULL);
'''

@contextmanager
def connect(write=False):
    db = sqlite3.connect(current_app.config['DATABASE_PATH'], timeout=15)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    db.execute('PRAGMA busy_timeout=15000')
    try:
        if write:
            db.execute('BEGIN IMMEDIATE')
        yield db
        db.commit()
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()


def init_db():
    Path(current_app.config['DATABASE_PATH']).parent.mkdir(parents=True, exist_ok=True)
    with connect() as db:
        db.execute('PRAGMA journal_mode=WAL')
        db.executescript(SCHEMA)


def migrate():
    with connect(True) as db:
        cols={r['name'] for r in db.execute('PRAGMA table_info(students)')}
        for name,kind in [('login','TEXT'),('password_hash','TEXT'),('auth_version','INTEGER NOT NULL DEFAULT 0')]:
            if name not in cols: db.execute(f'ALTER TABLE students ADD COLUMN {name} {kind}')
        db.execute('CREATE UNIQUE INDEX IF NOT EXISTS student_login ON students(login) WHERE login IS NOT NULL')
        for r in db.execute('SELECT id,name_key FROM students WHERE login IS NULL').fetchall():
            key=r['name_key']; candidate=key
            if db.execute('SELECT 1 FROM students WHERE login=?',(candidate,)).fetchone(): candidate=f'{key} {r["id"]}'
            while db.execute('SELECT 1 FROM students WHERE login=?',(candidate,)).fetchone(): candidate+='x'
            db.execute('UPDATE students SET login=? WHERE id=?',(candidate,r['id']))
        db.execute('CREATE TABLE IF NOT EXISTS admin_account (id INTEGER PRIMARY KEY CHECK(id=1), login TEXT NOT NULL, password_hash TEXT NOT NULL, auth_version INTEGER NOT NULL DEFAULT 0)')
        db.execute('CREATE TABLE IF NOT EXISTS attempt_archive (id TEXT PRIMARY KEY, archived_at INTEGER NOT NULL, reason TEXT NOT NULL, snapshot TEXT NOT NULL)')
        db.execute('CREATE TABLE IF NOT EXISTS test_archive (id INTEGER PRIMARY KEY, archived_at INTEGER NOT NULL, snapshot TEXT NOT NULL)')
