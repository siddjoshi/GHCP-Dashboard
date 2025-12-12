# Multi-Enterprise GitHub & Copilot Analytics

Hybrid-ready reference implementation to ingest data from multiple GitHub enterprises (Copilot-only or full GHEC+GHAS) into a warehouse and expose a Power BI semantic model.

## Contents
- `docs/architecture.md` – high-level diagram and flow.
- `config/` – templates for enterprises, secrets, org mappings.
- `etl/` – Python ingestion/transform skeleton, rate-limit aware.
- `sql/schema.sql` – warehouse star schema DDL.
- `powerbi/model.md` – semantic model, relationships, DAX.
- `.github/workflows/ingest.yml` – scheduled ingestion workflow.

## Quick start
1. Copy `config/*.json` templates, fill enterprise slugs, PATs, and storage backend (ADLS/S3/local).
2. `pip install -r etl/requirements.txt`.
3. Run `python etl/ingest.py` then `python etl/transform.py`.
4. Deploy Power BI model using definitions in `powerbi/model.md`; set incremental refresh on fact tables.

Security note: PATs are for demo. Prefer GitHub App with least-privilege scopes for production.

