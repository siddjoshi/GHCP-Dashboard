-- Dimensions
CREATE TABLE dim_enterprise (
  ent_id BIGINT PRIMARY KEY,
  slug NVARCHAR(200),
  name NVARCHAR(200),
  plan NVARCHAR(100),
  created_at DATETIME2
);

CREATE TABLE dim_org (
  org_id BIGINT PRIMARY KEY,
  ent_id BIGINT,
  login NVARCHAR(200),
  name NVARCHAR(200),
  copilot_enabled BIT,
  ghas_enabled BIT,
  effective_from DATETIME2,
  effective_to DATETIME2,
  is_current BIT
);

CREATE TABLE dim_repo (
  repo_id BIGINT PRIMARY KEY,
  org_id BIGINT,
  name NVARCHAR(255),
  full_name NVARCHAR(400),
  visibility NVARCHAR(20),
  default_branch NVARCHAR(120),
  secret_scanning_enabled BIT,
  code_scanning_enabled BIT,
  effective_from DATETIME2,
  effective_to DATETIME2,
  is_current BIT
);

CREATE TABLE dim_user (
  user_id BIGINT PRIMARY KEY,
  login NVARCHAR(200),
  user_type NVARCHAR(20),
  created_at DATETIME2,
  email_hash CHAR(64),
  effective_from DATETIME2,
  effective_to DATETIME2,
  is_current BIT
);

CREATE TABLE dim_team (
  team_id BIGINT PRIMARY KEY,
  org_id BIGINT,
  name NVARCHAR(200),
  slug NVARCHAR(200),
  effective_from DATETIME2,
  effective_to DATETIME2,
  is_current BIT
);

CREATE TABLE dim_copilot_seat (
  seat_id BIGINT PRIMARY KEY,
  user_id BIGINT,
  ent_id BIGINT,
  org_id BIGINT,
  assigned_at DATETIME2,
  unassigned_at DATETIME2,
  effective_from DATETIME2,
  effective_to DATETIME2,
  is_current BIT
);

CREATE TABLE dim_date (
  date_id INT PRIMARY KEY,
  calendar_date DATE,
  year INT,
  month INT,
  day INT,
  week INT
);

-- Facts
CREATE TABLE fact_copilot_usage (
  date_id INT,
  ent_id BIGINT,
  org_id BIGINT,
  repo_id BIGINT NULL,
  user_id BIGINT,
  editor NVARCHAR(50),
  language NVARCHAR(50),
  suggestions_offered BIGINT,
  suggestions_accepted BIGINT,
  suggestions_rejected BIGINT,
  lines_suggested BIGINT,
  lines_accepted BIGINT
);

CREATE TABLE fact_pr (
  pr_id BIGINT PRIMARY KEY,
  repo_id BIGINT,
  author_id BIGINT,
  created_at DATETIME2,
  merged_at DATETIME2,
  closed_at DATETIME2,
  first_review_at DATETIME2,
  lead_time_hours DECIMAL(10,2),
  review_time_hours DECIMAL(10,2),
  merge_time_hours DECIMAL(10,2),
  state NVARCHAR(30)
);

CREATE TABLE fact_commit (
  commit_sha NVARCHAR(64) PRIMARY KEY,
  repo_id BIGINT,
  author_id BIGINT,
  committed_at DATETIME2,
  files_changed INT,
  additions INT,
  deletions INT
);

CREATE TABLE fact_issue (
  issue_id BIGINT PRIMARY KEY,
  repo_id BIGINT,
  author_id BIGINT,
  state NVARCHAR(20),
  created_at DATETIME2,
  closed_at DATETIME2,
  sla_breached BIT
);

CREATE TABLE fact_ghas_alert (
  alert_id NVARCHAR(200) PRIMARY KEY,
  repo_id BIGINT,
  type NVARCHAR(50),
  severity NVARCHAR(20),
  created_at DATETIME2,
  fixed_at DATETIME2,
  sla_breached BIT
);

-- New tables for enhanced metrics

CREATE TABLE dim_team (
  team_id BIGINT PRIMARY KEY,
  org_id BIGINT,
  name NVARCHAR(200),
  slug NVARCHAR(200),
  description NVARCHAR(500),
  privacy NVARCHAR(20),
  effective_from DATETIME2,
  effective_to DATETIME2,
  is_current BIT,
  FOREIGN KEY (org_id) REFERENCES dim_org(org_id)
);

CREATE TABLE bridge_team_user (
  team_id BIGINT,
  user_id BIGINT,
  org_id BIGINT,
  role NVARCHAR(50),
  added_at DATETIME2,
  PRIMARY KEY (team_id, user_id),
  FOREIGN KEY (team_id) REFERENCES dim_team(team_id),
  FOREIGN KEY (user_id) REFERENCES dim_user(user_id),
  FOREIGN KEY (org_id) REFERENCES dim_org(org_id)
);

CREATE TABLE fact_developer_activity_daily (
  date_id INT,
  user_id BIGINT,
  repo_id BIGINT,
  commits INT,
  lines_added INT,
  lines_deleted INT,
  net_lines INT,
  files_changed INT,
  prs_opened INT,
  prs_merged INT,
  issues_opened INT,
  PRIMARY KEY (date_id, user_id, repo_id),
  FOREIGN KEY (date_id) REFERENCES dim_date(date_id),
  FOREIGN KEY (user_id) REFERENCES dim_user(user_id),
  FOREIGN KEY (repo_id) REFERENCES dim_repo(id)
);

CREATE TABLE fact_deployment (
  deployment_id BIGINT PRIMARY KEY,
  repo_id BIGINT,
  environment NVARCHAR(100),
  ref NVARCHAR(200),
  created_at DATETIME2,
  updated_at DATETIME2,
  creator_id BIGINT,
  task NVARCHAR(200),
  date_id INT,
  FOREIGN KEY (repo_id) REFERENCES dim_repo(id),
  FOREIGN KEY (creator_id) REFERENCES dim_user(user_id),
  FOREIGN KEY (date_id) REFERENCES dim_date(date_id)
);

CREATE TABLE fact_workflow_run (
  run_id BIGINT PRIMARY KEY,
  workflow_id BIGINT,
  repo_id BIGINT,
  name NVARCHAR(200),
  status NVARCHAR(50),
  conclusion NVARCHAR(50),
  created_at DATETIME2,
  run_started_at DATETIME2,
  updated_at DATETIME2,
  duration_seconds DECIMAL(10,2),
  triggering_actor_id BIGINT,
  date_id INT,
  FOREIGN KEY (repo_id) REFERENCES dim_repo(id),
  FOREIGN KEY (triggering_actor_id) REFERENCES dim_user(user_id),
  FOREIGN KEY (date_id) REFERENCES dim_date(date_id)
);

