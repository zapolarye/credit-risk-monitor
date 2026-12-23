-- Raw data contains one row per credit-card client. Demographic columns are not
-- loaded into this portfolio case: they are not needed for aggregate monitoring.
CREATE VIEW client AS
SELECT id AS client_id, limit_bal AS credit_limit_ntd, default_next_month,
       CASE WHEN limit_bal < 50000 THEN '1 · <50k'
            WHEN limit_bal < 150000 THEN '2 · 50–149k'
            WHEN limit_bal < 300000 THEN '3 · 150–299k'
            ELSE '4 · ≥300k' END AS limit_band
FROM raw_card;

-- PAY_0 is September, PAY_2 August, PAY_6 April. Bill and payment suffixes
-- map Sep=1, Aug=2 ... Apr=6. The target is not copied into monthly facts.
CREATE VIEW repayment_long AS
SELECT id AS client_id, '2005-04-01' AS month, pay_6 AS pay_status, bill_amt6 AS bill_ntd, pay_amt6 AS payment_ntd FROM raw_card
UNION ALL SELECT id,'2005-05-01',pay_5,bill_amt5,pay_amt5 FROM raw_card
UNION ALL SELECT id,'2005-06-01',pay_4,bill_amt4,pay_amt4 FROM raw_card
UNION ALL SELECT id,'2005-07-01',pay_3,bill_amt3,pay_amt3 FROM raw_card
UNION ALL SELECT id,'2005-08-01',pay_2,bill_amt2,pay_amt2 FROM raw_card
UNION ALL SELECT id,'2005-09-01',pay_0,bill_amt1,pay_amt1 FROM raw_card;

CREATE VIEW repayment_fact AS
SELECT r.*, c.credit_limit_ntd, c.limit_band,
       CASE WHEN pay_status<=0 THEN '0 · No positive delay'
            WHEN pay_status=1 THEN '1 · 1 month'
            WHEN pay_status=2 THEN '2 · 2 months'
            ELSE '3 · 3+ months' END AS stage,
       CASE WHEN pay_status<=0 THEN 0 WHEN pay_status=1 THEN 1
            WHEN pay_status=2 THEN 2 ELSE 3 END AS stage_id,
       MAX(bill_ntd,0) AS positive_bill_ntd
FROM repayment_long r JOIN client c USING(client_id);

CREATE VIEW stage_transition AS
WITH lagged AS (
  SELECT client_id, month, stage, stage_id,
         LAG(stage) OVER(PARTITION BY client_id ORDER BY month) AS from_stage,
         LAG(stage_id) OVER(PARTITION BY client_id ORDER BY month) AS from_stage_id
  FROM repayment_fact
)
SELECT month, from_stage, from_stage_id, stage AS to_stage, stage_id AS to_stage_id,
       CASE WHEN stage_id>from_stage_id THEN 'Worsened'
            WHEN stage_id<from_stage_id THEN 'Improved' ELSE 'Unchanged' END AS migration
FROM lagged WHERE from_stage_id IS NOT NULL;

-- One row/client in September plus observed outcome in following month.
CREATE VIEW september_outcome AS
SELECT r.client_id,r.limit_band,r.stage,r.stage_id,r.positive_bill_ntd,r.credit_limit_ntd,
       c.default_next_month
FROM repayment_fact r JOIN client c USING(client_id)
WHERE month='2005-09-01';
