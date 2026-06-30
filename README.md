# Candidate Profile Unifier

Turns many messy candidate sources into **one clean, canonical profile** —
normalized formats, deduplicated values, full **provenance** (where each value
came from) and **confidence** — then **projects** that profile into whatever
output schema a caller asks for at runtime, with **no code changes**.

Built for the Eightfold engineering task.

---

## What it does

```
        structured                unstructured
   ┌──────────────────┐      ┌───────────────────────────┐
   │ Recruiter CSV     │      │ GitHub  LinkedIn  Resume  │
   │ ATS JSON          │      │ Recruiter notes (.txt)    │
   └──────────────────┘      └───────────────────────────┘
            │                            │
            └──────────────┬─────────────┘
                           ▼
   detect → extract → normalize → group → merge (+provenance,+confidence)
                           ▼
                 Canonical Profile  (internal record)
                           ▼
                 Projection layer  ── runtime config ──▶  requested schema
                           ▼
                  validated JSON output
```

* **Sources** (handles ≥1 from each group): `recruiter_csv`, `ats_json`
  (structured); `github`, `linkedin`, `resume` (.txt/.pdf/.docx), `notes`
  (unstructured).
* **Normalization**: phones → **E.164**, dates → **YYYY-MM**, country →
  **ISO-3166 alpha-2**, skills → **canonical names**, emails lowercased/deduped.
* **Merge**: records for the same person are grouped (by email, then name);
  each field is resolved by source trust + cross-source agreement.
* **Provenance + confidence**: every field records which source(s) it came from
  and how it was obtained; confidence rises when independent sources agree.
* **Configurable output**: select/rename/remap fields, per-field normalization,
  toggle provenance/confidence, and choose `null | omit | error` on missing.

---

## Setup

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

Only `pydantic` and `phonenumbers` are required. `pypdf` / `python-docx` /
`pycountry` are optional (the engine degrades gracefully without them).

---

## Run it

### Step 1: Run the Pipeline (Default Canonical Profile)
Merge all six sample inputs into one unified candidate profile. Since Windows PowerShell does not support wildcard globbing (like `*.*`) automatically, use the exact file list:

* **For Windows (PowerShell/CMD):**
  ```powershell
  python -m unifier samples/inputs/recruiter_export.csv samples/inputs/ats_blob.json samples/inputs/github_maya.json samples/inputs/linkedin_maya.json samples/inputs/resume_maya.txt samples/inputs/notes_recruiter.txt
  ```

* **For macOS / Linux:**
  ```bash
  python -m unifier samples/inputs/*
  ```

---

### Step 2: Run with Custom Runtime Configuration (Schema Projection)
Project the unified candidate profile into a custom schema using the runtime configurations without code modifications:

* **For Windows (PowerShell/CMD):**
  ```powershell
  python -m unifier samples/inputs/recruiter_export.csv samples/inputs/ats_blob.json samples/inputs/github_maya.json samples/inputs/linkedin_maya.json samples/inputs/resume_maya.txt samples/inputs/notes_recruiter.txt --config samples/configs/custom_minimal.json
  ```

* **For macOS / Linux:**
  ```bash
  python -m unifier samples/inputs/* --config samples/configs/custom_minimal.json
  ```

---

### Step 3: Write Output to a File
To save the output json into the expected directory:

```powershell
python -m unifier samples/inputs/recruiter_export.csv samples/inputs/ats_blob.json samples/inputs/github_maya.json samples/inputs/linkedin_maya.json samples/inputs/resume_maya.txt samples/inputs/notes_recruiter.txt --out samples/expected/maya_default.json
```

A second example config, `samples/configs/recruiter_view.json`, shows
renaming + nested source paths + `on_missing: "omit"` + provenance on.

**Running the Web UI Interface** (interactive web dashboard):

1. Start the FastAPI development server:
   ```bash
   python -m uvicorn web.app:app --reload
   ```
   *(If port `8000` is already in use by another service, start the server on a different port like `8089` using: `python -m uvicorn web.app:app --port 8089 --reload`)*

2. Open your web browser and navigate to:
   `http://127.0.0.1:8000` (or the port specified).

3. In the Web UI, you can click **"Run Sample Candidate (Maya)"** to see live pipeline processing, or upload your own files and config JSON!

---

## Output shape (default canonical schema)

```jsonc
{
  "candidate_id": "cand_xxxxxxxxxx",
  "full_name": "Maya Patel",
  "emails": ["maya.patel@example.com", "maya@mayapatel.dev"],
  "phones": ["+14155550137"],
  "location": { "city": "San Francisco", "region": "CA", "country": "US" },
  "links": { "linkedin": "...", "github": "...", "portfolio": "...", "other": [] },
  "headline": "Senior Backend Engineer",
  "years_experience": 7,
  "skills": [{ "name": "Python", "confidence": 0.99, "sources": ["ats_json","github","linkedin","resume","notes"] }],
  "experience": [{ "company": "Globex", "title": "Senior Backend Engineer", "start": "2021-03", "end": null, "summary": "..." }],
  "education": [{ "institution": "UC Berkeley", "degree": "B.S.", "field": "Computer Science", "end_year": 2018 }],
  "provenance": [{ "field": "emails", "source": "recruiter_csv", "method": "csv_field" }],
  "overall_confidence": 0.93
}
```

A custom config (`custom_minimal.json`) instead yields, for example:

```json
{
  "full_name": "Maya Patel",
  "primary_email": "maya.patel@example.com",
  "phone": "+14155550137",
  "skills": ["AWS", "Distributed Systems", "Docker", "Go", "JavaScript", "Kubernetes", "Leadership", "PostgreSQL", "Python", "SQL", "System Design"],
  "overall_confidence": 0.93
}
```

---

## Tests

```bash
pytest -q
```

Covers normalization, projection (incl. `required`/`on_missing`/type checks),
the full merge pipeline, determinism, and **edge cases** (garbage JSON, missing
files — the run never crashes).

---

## Project layout

```
unifier/
  canonical.py     # internal canonical schema (pydantic)
  normalize/       # pure, deterministic normalizers (phones/dates/country/skills/emails)
  sources/         # one adapter per source type + detection/dispatch
  merge.py         # grouping + conflict resolution + provenance + confidence
  projection.py    # config-driven projection + validation (the "twist")
  config.py        # runtime output-config model
  pipeline.py      # detect -> extract -> merge -> project orchestration
  cli.py           # thin CLI surface
samples/           # sample inputs + example configs
tests/             # pytest suite
DESIGN.md          # one-page design (export to <Name>_<Email>_Eightfold.pdf)
```

## Known limitations

See **DESIGN.md** for design rationale and the full edge-case list (e.g. cross-
source company-name variants like "Globex" vs "Globex Corp" are treated as
distinct experience entries; acceptance/identity matching is heuristic).
