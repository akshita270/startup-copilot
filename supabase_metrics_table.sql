create table if not exists agent_metrics (
  id uuid default gen_random_uuid() primary key,
  agent_name text not null,
  run_id text not null,
  success boolean not null default true,
  latency_ms integer not null default 0,
  error text,
  created_at timestamptz default now()
);

create index on agent_metrics (agent_name);
create index on agent_metrics (created_at desc);
