create or replace view cf_v_reg_latest as
  select distinct on (registration_id) registration_id, status, effective_at from cf_registration_history order by registration_id, effective_at desc;

create or replace view cf_v_funnel as
with ext as (select person_id, first_campaign_id, first_touch_source from cf_people where person_type='external'),
 ident as (select first_campaign_id campaign_id, count(*) n from ext where first_touch_source='campaign' group by 1),
 started as (select e.first_campaign_id campaign_id, count(distinct e.person_id) n from ext e join cf_interactions i on i.person_id=e.person_id and i.event_type='registration_start' where e.first_touch_source='campaign' group by 1),
 reg as (select r.campaign_id, count(distinct r.person_id) n from cf_registrations r join ext on ext.person_id=r.person_id group by 1),
 conf as (select r.campaign_id, count(distinct r.person_id) n from cf_registrations r join ext on ext.person_id=r.person_id join cf_v_reg_latest l on l.registration_id=r.registration_id and l.status='confirmed' group by 1),
 att as (select c.campaign_id, count(distinct c.person_id) n from cf_checkins c join ext on ext.person_id=c.person_id where c.result='admitted' and c.verification='verified' and c.campaign_id is not null group by 1),
 opt as (select e.first_campaign_id campaign_id, count(distinct e.person_id) n from ext e join cf_interactions i on i.person_id=e.person_id and i.event_type='opted_out' where e.first_touch_source='campaign' group by 1),
 mk as (select campaign_id, sum(marketing_spend_inr) spend, sum(impressions) impressions, sum(clicks) clicks, sum(reported_reach) reach, sum(landing_page_sessions) sessions, sum(registration_starts) reg_starts from cf_daily_marketing group by 1)
select c.campaign_id, c.campaign_name, c.channel, c.target_audience, c.owner_name, c.status,
 coalesce(i.n,0)::int identified, coalesce(s.n,0)::int started, coalesce(r.n,0)::int registered, coalesce(f.n,0)::int confirmed, coalesce(a.n,0)::int attended, coalesce(o.n,0)::int opted_out,
 coalesce(m.spend,0)::numeric spend, coalesce(m.impressions,0)::numeric impressions, coalesce(m.clicks,0)::numeric clicks, coalesce(m.reach,0)::numeric reach, coalesce(m.sessions,0)::numeric sessions, coalesce(m.reg_starts,0)::numeric reg_starts
from cf_campaigns c left join ident i using(campaign_id) left join started s using(campaign_id) left join reg r using(campaign_id) left join conf f using(campaign_id)
 left join att a using(campaign_id) left join opt o using(campaign_id) left join mk m using(campaign_id);

create or replace view cf_v_overview as
with ext as (select person_id from cf_people where person_type='external'),
 adm as (select c.person_id, c.campaign_id, (c.occurred_at at time zone 'Asia/Kolkata')::date d from cf_checkins c join ext on ext.person_id=c.person_id where c.result='admitted' and c.verification='verified')
select (select count(distinct person_id) from adm)::int unique_visitors,
 (select count(distinct person_id) from adm where campaign_id is null)::int walk_ins,
 (select count(*) from ext)::int identified_external_all,
 (select count(distinct r.person_id) from cf_registrations r join ext on ext.person_id=r.person_id)::int registrations,
 (select count(distinct r.person_id) from cf_registrations r join ext on ext.person_id=r.person_id join cf_v_reg_latest l on l.registration_id=r.registration_id and l.status='confirmed')::int confirmed,
 (select coalesce(sum(marketing_spend_inr),0) from cf_daily_marketing) spend,
 (select count(distinct person_id) from adm where d=date '2025-04-12')::int day1_visitors,
 (select count(distinct person_id) from adm where d=date '2025-04-13')::int day2_visitors,
 (select count(*) from (select person_id from adm group by 1 having count(distinct d)>1) x)::int both_days;

create or replace view cf_v_status_pool as
  select l.status, count(*)::int n from cf_registrations r join cf_people p on p.person_id=r.person_id and p.person_type='external' join cf_v_reg_latest l on l.registration_id=r.registration_id group by 1;

create or replace view cf_v_show_cohorts as
with conf as (select r.person_id, r.campaign_id, r.registered_at from cf_registrations r join cf_people p on p.person_id=r.person_id and p.person_type='external' join cf_v_reg_latest l on l.registration_id=r.registration_id and l.status='confirmed'),
 att as (select distinct person_id from cf_checkins where result='admitted' and verification='verified'),
 sig as (select person_id, bool_or(event_type='brochure_download') brochure, bool_or(event_type='event_question_submitted') question from cf_interactions group by 1),
 x as (select c.campaign_id, coalesce(s.brochure,false) brochure, coalesce(s.question,false) question,
   floor(extract(epoch from (timestamptz '2025-04-12 10:00+05:30' - c.registered_at))/86400) lead_days, (a.person_id is not null) attended
   from conf c left join sig s using(person_id) left join att a using(person_id))
select campaign_id, brochure, question,
 case when lead_days<=7 then '0-7' when lead_days<=14 then '8-14' when lead_days<=28 then '15-28' when lead_days<=42 then '29-42' else '43+' end lead_bucket,
 count(*)::int confirmed, count(*) filter (where attended)::int attended from x group by 1,2,3,4;

create or replace view cf_v_signal_showup as
with conf as (select r.person_id from cf_registrations r join cf_people p on p.person_id=r.person_id and p.person_type='external' join cf_v_reg_latest l on l.registration_id=r.registration_id and l.status='confirmed'),
 att as (select distinct person_id from cf_checkins where result='admitted' and verification='verified'),
 ev as (select distinct event_type from cf_interactions)
select ev.event_type,
 count(*) filter (where exists (select 1 from cf_interactions i where i.person_id=c.person_id and i.event_type=ev.event_type))::int confirmed_with,
 count(*) filter (where exists (select 1 from cf_interactions i where i.person_id=c.person_id and i.event_type=ev.event_type) and c.person_id in (select person_id from att))::int attended_with,
 count(*)::int confirmed_all, count(*) filter (where c.person_id in (select person_id from att))::int attended_all
from conf c cross join ev group by ev.event_type;

create or replace view cf_v_weekly as
select campaign_id, date_trunc('week', activity_date at time zone 'Asia/Kolkata')::date week_start, sum(marketing_spend_inr) spend, sum(clicks) clicks, sum(registration_starts) reg_starts
from cf_daily_marketing group by 1,2;

create or replace view cf_v_checkin_quality as
  select result, verification, source, count(*)::int records, count(distinct person_id)::int people from cf_checkins group by 1,2,3;

grant select on cf_v_reg_latest, cf_v_funnel, cf_v_overview, cf_v_status_pool, cf_v_show_cohorts, cf_v_signal_showup, cf_v_weekly, cf_v_checkin_quality to anon, authenticated;

do $$ declare v text; begin foreach v in array array['cf_v_reg_latest','cf_v_funnel','cf_v_overview','cf_v_status_pool','cf_v_show_cohorts','cf_v_signal_showup','cf_v_weekly','cf_v_checkin_quality'] loop execute format('alter view %I set (security_invoker = true)', v); end loop; end $$;

create or replace view cf_v_owner_summary with (security_invoker = true) as
select owner_name, count(*)::int campaigns, sum(identified)::int identified, sum(registered)::int registered, sum(confirmed)::int confirmed, sum(attended)::int attended,
 sum(spend)::numeric spend, round(sum(spend) / nullif(sum(attended), 0), 1) cost_per_attendee
from cf_v_funnel group by owner_name;

create or replace view cf_v_checkins_by_day with (security_invoker = true) as
select (occurred_at at time zone 'Asia/Kolkata')::date as day, source, result, verification, count(*)::int records, count(distinct person_id)::int people
from cf_checkins group by 1, 2, 3, 4;

create or replace view cf_v_status_by_campaign with (security_invoker = true) as
select r.campaign_id, l.status, count(*)::int n
from cf_registrations r
join cf_people p on p.person_id = r.person_id and p.person_type = 'external'
join cf_v_reg_latest l on l.registration_id = r.registration_id
group by 1, 2;

create or replace view cf_v_events_by_campaign with (security_invoker = true) as
select campaign_id, event_type, count(*)::int events, count(distinct person_id)::int people from cf_interactions group by 1, 2;

grant select on cf_v_owner_summary, cf_v_checkins_by_day, cf_v_status_by_campaign, cf_v_events_by_campaign to anon, authenticated;
