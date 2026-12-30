import hashlib
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE / ".erth-ai"


@contextmanager
def connect():
    ROOT.mkdir(mode=0o700, exist_ok=True)
    with closing(sqlite3.connect(ROOT / "local.db", timeout=15)) as db:
        db.row_factory = sqlite3.Row
        db.executescript("""
        CREATE TABLE IF NOT EXISTS chunks(
          id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT, file TEXT, discipline TEXT,
          level TEXT, date TEXT, kind TEXT, ref TEXT, text TEXT, vector TEXT, digest TEXT);
        CREATE INDEX IF NOT EXISTS by_project ON chunks(project,file);
        CREATE TABLE IF NOT EXISTS drawing_meta(
          chunk INTEGER PRIMARY KEY REFERENCES chunks(id) ON DELETE CASCADE,
          layer TEXT COLLATE NOCASE, element TEXT COLLATE NOCASE, floor TEXT COLLATE NOCASE);
        CREATE INDEX IF NOT EXISTS by_element ON drawing_meta(element,layer);
        PRAGMA foreign_keys=ON;
        CREATE TABLE IF NOT EXISTS settings(name TEXT PRIMARY KEY,value TEXT);
        CREATE TABLE IF NOT EXISTS tool_runs(
          trace_id TEXT PRIMARY KEY,project TEXT,tool TEXT,started REAL,latency INTEGER,error TEXT);
        CREATE INDEX IF NOT EXISTS by_tool_project ON tool_runs(project,started);
        CREATE TABLE IF NOT EXISTS runs(
          trace_id TEXT PRIMARY KEY, project TEXT, agent TEXT, started REAL, latency INTEGER,
          status TEXT, version TEXT, hash TEXT, steps TEXT, tokens INTEGER, hits INTEGER);
        """)
        with db:
            yield db


def prompts():
    return {
        p.stem: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted((BASE / "prompts").glob("v*.txt"))
    }


def version(db):
    v = db.execute("SELECT value FROM settings WHERE name='version'").fetchone()
    return v[0] if v else max(prompts())
