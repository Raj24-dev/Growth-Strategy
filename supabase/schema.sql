-- CampusFest Growth Center schema. Source tables mirror the workbook (cleaned: exact import repeats removed).
-- App tables: cf_tasks, cf_experiments, cf_settings. App-created rows in source tables use ids starting 'APP-' (or 'N' for campaigns).
create extension if not exists http with schema extensions;

create table if not exists cf_campaigns(campaign_id text primary key, campaign_name text not null, channel text, target_audience text, objective text, owner_name text,
  planned_start_at timestamptz, planned_end_at timestamptz, status text not null default 'active');
create table if not exists cf_targets(effective_at timestamptz primary key, identified_external_people_goal numeric, registration_goal numeric, unique_external_visitors_goal numeric, marketing_budget_inr numeric, target_version text);
create table if not exists cf_daily_marketing(activity_id text primary key, campaign_id text references cf_campaigns, activity_date timestamptz, impressions numeric, clicks numeric, reported_reach numeric, landing_page_sessions numeric, registration_starts numeric, marketing_spend_inr numeric);
create table if not exists cf_people(person_id text primary key, person_type text, first_touch_source text, first_campaign_id text, first_seen_at timestamptz);
create table if not exists cf_interactions(interaction_id text primary key, person_id text, campaign_id text, event_type text, occurred_at timestamptz);
create table if not exists cf_registrations(registration_id text primary key, person_id text, campaign_id text, registered_at timestamptz);
create table if not exists cf_registration_history(history_id text primary key, registration_id text, status text, effective_at timestamptz);
create table if not exists cf_checkins(event_id text primary key, person_id text, registration_id text, campaign_id text, result text, verification text, source text, occurred_at timestamptz);
create index if not exists cf_i_person on cf_interactions(person_id, event_type);
create index if not exists cf_r_person on cf_registrations(person_id);
create index if not exists cf_c_person on cf_checkins(person_id);
create index if not exists cf_h_reg on cf_registration_history(registration_id, effective_at);

create table if not exists cf_tasks(id text primary key default ('T'||substr(md5(random()::text),1,8)), title text not null, campaign_id text, owner text, due date,
  status text not null default 'todo' check (status in ('todo','doing','done')), source text not null default 'manual', created_at timestamptz not null default now());
create table if not exists cf_experiments(idea int primary key, name text not null, kpi text, scale_if text, change_if text, stop_if text, scale_at numeric, stop_at numeric,
  higher_is_better boolean not null default true, reading numeric, status text not null default 'planned', notes text, updated_at timestamptz not null default now());
create table if not exists cf_settings(key text primary key, value jsonb not null);

-- Loader: reads {"cols":[..],"rows":[[..]]} from a URL and inserts into a table. Timestamps in the files are IST.
create or replace function cf_load(tbl text, url text) returns int language plpgsql set timezone to 'Asia/Kolkata' as $$
declare j jsonb; cols text[]; n int; st int; cl text;
begin
  perform extensions.http_set_curlopt('CURLOPT_TIMEOUT','90');
  select h.status, h.content::jsonb into st, j from extensions.http_get(url) h;
  if st <> 200 then raise exception 'HTTP % for %', st, url; end if;
  select array(select jsonb_array_elements_text(j->'cols')) into cols;
  select string_agg(quote_ident(c), ',') into cl from unnest(cols) c;
  execute format('insert into %I(%s) select %s from jsonb_populate_recordset(null::%I, (select jsonb_agg(jsonb_object($1, array(select jsonb_array_elements_text(r)))) from jsonb_array_elements($2->''rows'') r)) on conflict do nothing', tbl, cl, cl, tbl) using cols, j;
  get diagnostics n = row_count; return n;
end $$;

-- Row level security: everyone can read; writes only where the app needs them (source rows are immutable).
do $$ declare t text; begin
  foreach t in array array['cf_campaigns','cf_targets','cf_daily_marketing','cf_people','cf_interactions','cf_registrations','cf_registration_history','cf_checkins','cf_tasks','cf_experiments','cf_settings'] loop
    execute format('alter table %I enable row level security', t);
    execute format('drop policy if exists "read_%1$s" on %1$I', t);
    execute format('create policy "read_%1$s" on %1$I for select to anon, authenticated using (true)', t);
    execute format('grant select on %I to anon, authenticated', t);
  end loop;
end $$;
grant insert, update, delete on cf_tasks, cf_experiments, cf_settings to anon, authenticated;
grant insert, update, delete on cf_campaigns to anon, authenticated;
grant insert, delete on cf_daily_marketing, cf_checkins, cf_registration_history to anon, authenticated;
do $$ begin
  create policy w_tasks on cf_tasks for all to anon, authenticated using (true) with check (true);
  create policy w_exp on cf_experiments for all to anon, authenticated using (true) with check (true);
  create policy w_set on cf_settings for all to anon, authenticated using (true) with check (true);
  create policy w_camp_upd on cf_campaigns for update to anon, authenticated using (true) with check (true);
  create policy w_camp_ins on cf_campaigns for insert to anon, authenticated with check (campaign_id like 'N%');
  create policy w_camp_del on cf_campaigns for delete to anon, authenticated using (campaign_id like 'N%');
  create policy w_dm_ins on cf_daily_marketing for insert to anon, authenticated with check (activity_id like 'APP-%');
  create policy w_dm_del on cf_daily_marketing for delete to anon, authenticated using (activity_id like 'APP-%');
  create policy w_ci_ins on cf_checkins for insert to anon, authenticated with check (event_id like 'APP-%');
  create policy w_ci_del on cf_checkins for delete to anon, authenticated using (event_id like 'APP-%');
  create policy w_rh_ins on cf_registration_history for insert to anon, authenticated with check (history_id like 'APP-%');
  create policy w_rh_del on cf_registration_history for delete to anon, authenticated using (history_id like 'APP-%');
exception when duplicate_object then null; end $$;

-- Hardening (applied after load): the loader is for the project owner only; views run with the caller's rights.
revoke execute on function public.cf_load(text, text) from public, anon, authenticated;
alter function public.cf_load(text, text) set search_path = public, extensions;
