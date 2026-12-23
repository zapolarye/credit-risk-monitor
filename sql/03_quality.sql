SELECT 'unique_client_key' AS check_name, COUNT(*)-COUNT(DISTINCT client_id) AS failures FROM client
UNION ALL SELECT 'raw_rows_expected', ABS(COUNT(*)-30000) FROM client
UNION ALL SELECT 'no_invalid_limit_or_target',COUNT(*) FROM client WHERE credit_limit_ntd<=0 OR default_next_month NOT IN (0,1) OR default_next_month IS NULL
UNION ALL SELECT 'monthly_fact_rows_expected', ABS(COUNT(*)-180000) FROM repayment_fact
UNION ALL SELECT 'unique_client_month',COUNT(*) FROM (SELECT client_id,month FROM repayment_fact GROUP BY client_id,month HAVING COUNT(*)<>1)
UNION ALL SELECT 'monthly_status_domain',COUNT(*) FROM repayment_fact WHERE pay_status NOT BETWEEN -2 AND 9 OR pay_status IS NULL
UNION ALL SELECT 'payments_nonnegative',COUNT(*) FROM repayment_fact WHERE payment_ntd<0 OR payment_ntd IS NULL
UNION ALL SELECT 'transition_rows_expected',ABS(COUNT(*)-150000) FROM stage_transition
UNION ALL SELECT 'transition_month_totals',COUNT(*) FROM (SELECT month FROM stage_transition GROUP BY month HAVING COUNT(*)<>30000)
UNION ALL SELECT 'default_reconciliation',ABS(SUM(default_next_month)-6636) FROM september_outcome
UNION ALL SELECT 'stage_total_reconciliation',ABS(SUM(clients)-30000) FROM risk_by_stage
UNION ALL SELECT 'limit_total_reconciliation',ABS(SUM(clients)-30000) FROM risk_by_limit
UNION ALL SELECT 'roll_matrix_cohort_reconciliation',COUNT(*) FROM
 (SELECT month,from_stage_id FROM roll_matrix GROUP BY month,from_stage_id
   HAVING SUM(transitions)<>MAX(from_clients));
