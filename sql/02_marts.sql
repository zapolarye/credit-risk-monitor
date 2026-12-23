CREATE VIEW monthly_monitor AS
SELECT month,COUNT(*) AS clients,SUM(pay_status>0) AS late_1plus,
       SUM(pay_status>=2) AS late_2plus,SUM(pay_status>=3) AS late_3plus,
       SUM(positive_bill_ntd) AS positive_bill_ntd,
       SUM(CASE WHEN pay_status>=2 THEN positive_bill_ntd ELSE 0 END) AS late_2plus_bill_ntd,
       SUM(credit_limit_ntd) AS credit_limit_ntd,SUM(payment_ntd) AS payments_ntd
FROM repayment_fact GROUP BY month;

CREATE VIEW portfolio_summary AS
SELECT COUNT(*) AS clients,SUM(default_next_month) AS next_month_defaults,
       SUM(stage_id>=1) AS september_late_1plus,
       SUM(stage_id>=2) AS september_late_2plus,
       SUM(positive_bill_ntd) AS positive_bill_ntd,
       SUM(CASE WHEN stage_id>=2 THEN positive_bill_ntd ELSE 0 END) AS late_2plus_bill_ntd,
       SUM(credit_limit_ntd) AS credit_limit_ntd
FROM september_outcome;

CREATE VIEW risk_by_stage AS
SELECT stage,stage_id,COUNT(*) AS clients,SUM(default_next_month) AS defaults,
       SUM(positive_bill_ntd) AS positive_bill_ntd,SUM(credit_limit_ntd) AS credit_limit_ntd
FROM september_outcome GROUP BY stage,stage_id;

CREATE VIEW risk_by_limit AS
SELECT limit_band,COUNT(*) AS clients,SUM(default_next_month) AS defaults,
       SUM(positive_bill_ntd) AS positive_bill_ntd,SUM(credit_limit_ntd) AS credit_limit_ntd
FROM september_outcome GROUP BY limit_band;

CREATE VIEW risk_matrix AS
SELECT stage,stage_id,limit_band,COUNT(*) AS clients,SUM(default_next_month) AS defaults,
       SUM(positive_bill_ntd) AS positive_bill_ntd
FROM september_outcome GROUP BY stage,stage_id,limit_band;

CREATE VIEW roll_matrix AS
WITH flow AS (
 SELECT month,from_stage,from_stage_id,to_stage,to_stage_id,COUNT(*) AS transitions
 FROM stage_transition GROUP BY month,from_stage,from_stage_id,to_stage,to_stage_id
), cohort AS (
 SELECT month,from_stage,from_stage_id,SUM(transitions) AS from_clients
 FROM flow GROUP BY month,from_stage,from_stage_id
), stages AS (
 SELECT DISTINCT stage AS to_stage,stage_id AS to_stage_id FROM repayment_fact
)
SELECT c.month,c.from_stage,c.from_stage_id,s.to_stage,s.to_stage_id,
       COALESCE(f.transitions,0) AS transitions,c.from_clients
FROM cohort c CROSS JOIN stages s
LEFT JOIN flow f ON c.month=f.month AND c.from_stage_id=f.from_stage_id AND s.to_stage_id=f.to_stage_id;

CREATE VIEW migration_trend AS
SELECT month,migration,COUNT(*) AS transitions
FROM stage_transition GROUP BY month,migration;
