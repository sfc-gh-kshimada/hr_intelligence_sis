-- ============================================================
-- 04_cortex_search.sql
-- Cortex Search サービスの作成
-- EMPLOYEE_PROFILES.PROFILE_TEXT を対象にセマンティック検索インデックスを構築
-- ============================================================

USE WAREHOUSE HR_WH;
USE DATABASE HR_INTELLIGENCE;
USE SCHEMA PILOT;

-- Cortex Search サービス作成
-- PROFILE_TEXT に対して自動的にベクトルインデックスを構築する
CREATE OR REPLACE CORTEX SEARCH SERVICE EMPLOYEE_SEARCH
  ON PROFILE_TEXT
  ATTRIBUTES
    EMPLOYEE_ID,
    PERIOD,
    SKILLS,
    CERTIFICATIONS,
    ACHIEVEMENTS,
    LANGUAGES
  WAREHOUSE = HR_WH
  TARGET_LAG = '1 hour'
AS (
  SELECT
    ep.PROFILE_ID,
    ep.EMPLOYEE_ID,
    ep.PERIOD,
    ep.PROFILE_TEXT,
    ep.SKILLS::VARCHAR       AS SKILLS,
    ep.CERTIFICATIONS::VARCHAR AS CERTIFICATIONS,
    ep.ACHIEVEMENTS::VARCHAR   AS ACHIEVEMENTS,
    ep.LANGUAGES::VARCHAR      AS LANGUAGES,
    -- 結合した追加属性（フィルタリング用）
    e.LAST_NAME || e.FIRST_NAME  AS EMPLOYEE_NAME,
    e.GRADE,
    e.TITLE,
    d.DEPT_NAME,
    d.DEPT_ID,
    e.HIRE_DATE,
    e.STATUS
  FROM EMPLOYEE_PROFILES ep
  JOIN EMPLOYEES   e ON ep.EMPLOYEE_ID = e.EMPLOYEE_ID
  JOIN DEPARTMENTS d ON e.DEPT_ID      = d.DEPT_ID
  WHERE e.STATUS = 'active'
);

-- サービス確認
SHOW CORTEX SEARCH SERVICES IN SCHEMA HR_INTELLIGENCE.PILOT;

-- 動作テスト（Snowsight SQL で確認）
-- SELECT PARSE_JSON(
--   SNOWFLAKE.CORTEX.SEARCH_PREVIEW(
--     'HR_INTELLIGENCE.PILOT.EMPLOYEE_SEARCH',
--     '{"query": "Python データ分析 機械学習", "columns": ["EMPLOYEE_NAME","DEPT_NAME","PROFILE_TEXT"], "limit": 5}'
--   )
-- );