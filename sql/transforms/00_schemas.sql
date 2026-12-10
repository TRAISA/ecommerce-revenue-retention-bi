-- Rebuild the modelled layers from scratch on every run.
-- intermediate: helper tables used while building the marts (not for reporting)
-- marts:        the star schema that Power BI and the dashboards read
-- analytics:    KPI views on top of the marts
DROP SCHEMA IF EXISTS analytics CASCADE;
DROP SCHEMA IF EXISTS marts CASCADE;
DROP SCHEMA IF EXISTS intermediate CASCADE;
CREATE SCHEMA intermediate;
CREATE SCHEMA marts;
CREATE SCHEMA analytics;
