# Architecture (Hybrid-ready)

```mermaid
flowchart LR
  subgraph ghCloud [GitHub Enterprises]
    ghec1[GHEC+GHAS]
    copilotOnly[Copilot-only]
  end
  ghApi[GitHub REST/GraphQL\nCopilot Business API\nGHAS Alerts API]
  sched[Scheduler\n(GitHub Actions/Azure Function/Lambda)]
  fetch[Python Ingestion\n(rate-limit aware)]
  rawStore[(Raw JSON\nADLS/S3/local)]
  curStore[(Curated Warehouse\nAzure SQL/Redshift)]
  pbi[Power BI Service\nSemantic Model + RLS]
  ghCloud-->ghApi
  ghApi-->fetch
  sched-->fetch
  fetch-->rawStore
  rawStore-->curStore
  curStore-->pbi
  pbi-->pbiRefresh[(Incremental Refresh\n+ Partitions)]
```

Key points
- Modular: enterprises and org allowlists in `config/enterprises.json`.
- Storage abstraction: ADLS, S3, or local selectable in `config/secrets.json`.
- Raw zone keeps full JSON for replay/backfill; curated zone applies star schema and SCD2.
- Incremental: facts partitioned by month; audit logs paginated via `after` cursor.
- Security: PATs supported; document upgrade path to GitHub App (least privilege).

