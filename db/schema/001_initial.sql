CREATE TABLE IF NOT EXISTS vacancies (
    id TEXT PRIMARY KEY,
    dedupe_key TEXT NOT NULL UNIQUE,
    source TEXT NOT NULL,
    source_url TEXT,
    external_id TEXT,
    company TEXT,
    title TEXT,
    location TEXT,
    work_format TEXT,
    salary_from REAL,
    salary_to REAL,
    currency TEXT,
    description TEXT,
    responsibilities_json TEXT NOT NULL DEFAULT '[]',
    requirements_json TEXT NOT NULL DEFAULT '{}',
    raw_text TEXT,
    raw_payload_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'new',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_vacancies_status ON vacancies(status);
CREATE INDEX IF NOT EXISTS idx_vacancies_company_title ON vacancies(company, title);
