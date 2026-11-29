-- Experiments (thresholds from slide 3) and the default 2026 plan. Safe to re-run.
insert into cf_experiments(idea,name,kpi,scale_if,change_if,stop_if,scale_at,stop_at,higher_is_better) values
(1,'Swap the money (Paid Social and Creators to 50%)','Cost per attendee of the added spend (Rs)','Added rupees stay at or under Rs 140 per attendee: release the next 25% tranche','Rs 140 to 274: hold spend, test a second audience','Added rupees cost Rs 274 or more, the price of the Paid Social we cut',140,274,false),
(2,'Pass-pack at confirmation','Show-up lift of treated vs hold-out (pts)','Treated show-up at least 4 pts above hold-out','+1 to +4 pts: change the pack, keep the test','Zero or negative difference at T-0',4,0,true),
(3,'Finish-line rescue','Start-to-registered, Paid Social and Creators (%)','At least 91% by week 5','87% to 91%: tighten the 24-hour follow-up','At or below 87% after 3 weeks',91,87,true),
(4,'Early-bird refresh','Show-up of 43+ day registrants (%)','At least 78%','74% to 78%: add one more touch','At or below 74% at T-0',78,74,true),
(5,'Second-chance desk','Recovery rate of the 300 unconfirmed registrations (%)','At least 20% recovered and capacity free','10% to 20%: narrow to the 88 waitlisted','Below 10% after 2 weeks, or capacity reached',20,10,true)
on conflict (idea) do nothing;
insert into cf_settings(key,value) values ('plan', '{"m":0.6,"g_base":0.5,"g_stretch":1.0,"rec_stretch":0.2,"case":"base","spend_base":{"C01":42000,"C02":46500,"C03":29500,"C04":62000,"C05":38000,"C06":28000,"C07":28000},"spend_stretch":{"C01":64000,"C02":46500,"C03":29500,"C04":62000,"C05":38000,"C06":28000,"C07":32000},"ops_base":26000,"ops_stretch":26000}'::jsonb) on conflict (key) do nothing;
