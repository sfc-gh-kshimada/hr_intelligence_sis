-- ============================================================
-- 02_load_data.sql
-- CSV → Snowflake テーブルへのデータ投入
--
-- 手順:
--   1. Snowsight の「Data > Add Data > Load files」または
--      「Databases > HR_INTELLIGENCE > PILOT > Stages > HR_STAGE」
--      から data/ フォルダ内の CSV を HR_STAGE にアップロード
--   2. 本スクリプトを実行
-- ============================================================

USE WAREHOUSE HR_WH;
USE DATABASE HR_INTELLIGENCE;
USE SCHEMA PILOT;

-- -------- 手動ロード（初回・都度実行） --------

COPY INTO DEPARTMENTS (DEPT_ID, DEPT_CODE, DEPT_NAME, PARENT_DEPT_ID, LEVEL)
FROM @HR_STAGE/departments.csv
ON_ERROR = 'CONTINUE';

COPY INTO EMPLOYEES (
  EMPLOYEE_ID, EMPLOYEE_CODE, LAST_NAME, FIRST_NAME, GENDER,
  DEPT_ID, TITLE, GRADE, HIRE_DATE, BIRTH_DATE, SALARY, MANAGER_ID, STATUS
)
FROM @HR_STAGE/employees.csv
ON_ERROR = 'CONTINUE';

COPY INTO GOALS_RAW (
  GOAL_ID, EMPLOYEE_ID, PERIOD, GOAL_TITLE,
  GOAL_DETAIL, ACHIEVEMENT_COMMENT, EVALUATION_SCORE, SUBMITTED_AT
)
FROM @HR_STAGE/goals_raw.csv
ON_ERROR = 'CONTINUE';

-- ロード結果確認
SELECT 'DEPARTMENTS' AS TBL, COUNT(*) AS CNT FROM DEPARTMENTS
UNION ALL
SELECT 'EMPLOYEES',   COUNT(*) FROM EMPLOYEES
UNION ALL
SELECT 'GOALS_RAW',   COUNT(*) FROM GOALS_RAW;


-- ============================================================
-- ※ 自動化オプション: Scheduled Task による定期取り込み
--    HR システムから定期的に CSV を HR_STAGE へ配置する場合
-- ============================================================

-- CREATE OR REPLACE TASK LOAD_GOALS_TASK
--   WAREHOUSE = HR_WH
--   SCHEDULE  = 'USING CRON 0 2 * * 1 Asia/Tokyo'   -- 毎週月曜 2:00 JST
--   COMMENT   = 'HR システム CSV を週次で自動取り込み'
-- AS
-- COPY INTO GOALS_RAW (
--   GOAL_ID, EMPLOYEE_ID, PERIOD, GOAL_TITLE,
--   GOAL_DETAIL, ACHIEVEMENT_COMMENT, EVALUATION_SCORE, SUBMITTED_AT
-- )
-- FROM @HR_STAGE/goals_raw.csv
-- ON_ERROR = 'CONTINUE';
--
-- ALTER TASK LOAD_GOALS_TASK RESUME;  -- タスクを有効化
