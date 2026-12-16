"""Deterministic validation and persistence for one vacancy."""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = PROJECT_ROOT / "db" / "schema" / "001_initial.sql"
DEFAULT_DB = PROJECT_ROOT / "data" / "jobpipe.sqlite3"
TRACKING_PARAMS = {"fbclid", "gclid", "yclid"}


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def normalize_url(value: str) -> str:
    parts = urlsplit(value.strip())
    if parts.scheme.lower() not in {"http", "https"} or not parts.netloc:
        raise ValueError("source_url must be an absolute http(s) URL")
    host = parts.hostname.lower() if parts.hostname else ""
    port = f":{parts.port}" if parts.port and not (
        (parts.scheme.lower() == "http" and parts.port == 80)
        or (parts.scheme.lower() == "https" and parts.port == 443)
    ) else ""
    netloc = host + port
    path = re.sub(r"/+$", "", parts.path) or "/"
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if not k.lower().startswith("utm_") and k.lower() not in TRACKING_PARAMS]
    return urlunsplit((parts.scheme.lower(), netloc, path, urlencode(sorted(query)), ""))


def validate_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a JSON object")
    clean = dict(payload)
    source = clean.get("source")
    if not isinstance(source, str) or not source.strip():
        raise ValueError("source is required")
    clean["source"] = source.strip()
    if not any(isinstance(clean.get(k), str) and clean[k].strip()
               for k in ("title", "description", "raw", "raw_text")):
        raise ValueError("at least one of title, description, raw, or raw_text is required")
    if clean.get("source_url"):
        clean["source_url"] = normalize_url(str(clean["source_url"]))
    requirements = clean.get("requirements", {})
    if not isinstance(requirements, (dict, list, str)):
        raise ValueError("requirements must be an object, array, or string")
    responsibilities = clean.get("responsibilities")
    if responsibilities is None:
        clean["responsibilities"] = []
    elif not isinstance(responsibilities, list) or not all(isinstance(r, str) for r in responsibilities):
        raise ValueError("responsibilities must be an array of strings")
    for field in ("salary_from", "salary_to"):
        value = clean.get(field)
        if value is not None:
            try:
                clean[field] = float(value)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"{field} must be numeric") from exc
    return clean


def dedupe_key(payload: dict) -> str:
    if payload.get("dedupe_key"):
        return str(payload["dedupe_key"]).strip()
    if payload.get("source_url"):
        identity = "url:" + payload["source_url"]
    elif payload.get("external_id"):
        identity = f"external:{payload['source'].lower()}:{str(payload['external_id']).strip()}"
    else:
        canonical = {k: payload.get(k) for k in ("source", "company", "title", "location")}
        identity = "content:" + json.dumps(canonical, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()


def connect(db_path: str | Path | None = None) -> sqlite3.Connection:
    path = Path(db_path or os.getenv("JOBPIPE_DB", str(DEFAULT_DB))).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    return conn


def ingest_vacancy(conn: sqlite3.Connection, payload: dict) -> dict:
    item = validate_payload(payload)
    key = dedupe_key(item)
    vacancy_id = str(uuid.uuid5(uuid.NAMESPACE_URL, key))
    now = utcnow()
    requirements = item.get("requirements", {})
    requirements_json = requirements if isinstance(requirements, str) else json.dumps(requirements, ensure_ascii=False)
    responsibilities = item.get("responsibilities", [])
    responsibilities_json = json.dumps(responsibilities, ensure_ascii=False)
    raw_json = json.dumps(item, ensure_ascii=False, sort_keys=True)
    conn.execute("""INSERT INTO vacancies (
      id,dedupe_key,source,source_url,external_id,company,title,location,work_format,
      salary_from,salary_to,currency,description,responsibilities_json,requirements_json,raw_text,
      raw_payload_json,status,created_at,updated_at)
      VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
      ON CONFLICT(dedupe_key) DO UPDATE SET
      source=excluded.source,source_url=excluded.source_url,external_id=excluded.external_id,
      company=excluded.company,title=excluded.title,location=excluded.location,
      work_format=excluded.work_format,salary_from=excluded.salary_from,salary_to=excluded.salary_to,
      currency=excluded.currency,description=excluded.description,
      responsibilities_json=excluded.responsibilities_json,requirements_json=excluded.requirements_json,raw_text=excluded.raw_text,
      raw_payload_json=excluded.raw_payload_json,updated_at=excluded.updated_at""",
      (vacancy_id,key,item["source"],item.get("source_url"),item.get("external_id"),
       item.get("company"),item.get("title"),item.get("location"),item.get("work_format"),
       item.get("salary_from"),item.get("salary_to"),item.get("currency"),
       item.get("description"),responsibilities_json,requirements_json,item.get("raw", item.get("raw_text")),raw_json,
       item.get("status","new"),now,now))
    conn.commit()
    row = conn.execute("SELECT id,dedupe_key,status,created_at,updated_at FROM vacancies WHERE dedupe_key=?", (key,)).fetchone()
    return {"ok": True, "vacancy_id": row["id"], "dedupe_key": row["dedupe_key"],
            "status": row["status"], "created_at": row["created_at"], "updated_at": row["updated_at"]}
