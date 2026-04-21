-- ============================================================
-- 03_cortex_extract.sql
-- Cortex AI (AI_EXTRACT) による目標テキストの構造化
-- フリーテキストからスキル・実績・資格等を抽出し
-- EMPLOYEE_PROFILES テーブルに格納する
-- ============================================================

USE WAREHOUSE HR_WH;
USE DATABASE HR_INTELLIGENCE;
USE SCHEMA PILOT;

-- AI_EXTRACT でスキル・実績・資格を抽出
-- ※ 初回実行に数分かかる場合があります
INSERT INTO EMPLOYEE_PROFILES (
  EMPLOYEE_ID,
  PERIOD,
  SKILLS,
  CERTIFICATIONS,
  ACHIEVEMENTS,
  LANGUAGES,
  PROFILE_TEXT,
  RAW_EXTRACT_JSON
)
WITH extracted AS (
  SELECT
    g.EMPLOYEE_ID,
    g.PERIOD,
    -- AI_EXTRACT でフリーテキストから構造化データを抽出
    SNOWFLAKE.CORTEX.AI_EXTRACT(
      g.GOAL_DETAIL || '\n\n【成果】\n' || COALESCE(g.ACHIEVEMENT_COMMENT, ''),
      {
        'skills':         'array of strings - 業務で活用・習得した技術スキルやツール（例: Python, SQL, Snowflake, Salesforce）',
        'certifications': 'array of strings - 取得した資格や認定（例: PMP, 情報処理技術者, ISO内部監査員）',
        'achievements':   'array of strings - 具体的な成果・実績（数値を含む場合はそのまま記載）',
        'languages':      'array of strings - プログラミング言語・フレームワーク（例: Python, R, SQL, JavaScript）'
      }
    ) AS extract_result,
    g.GOAL_TITLE || ' ' || g.GOAL_DETAIL || ' ' || COALESCE(g.ACHIEVEMENT_COMMENT, '') AS full_text
  FROM GOALS_RAW g
),
parsed AS (
  SELECT
    e.EMPLOYEE_ID,
    e.PERIOD,
    CASE WHEN e.extract_result:response:skills::STRING = 'None' THEN NULL
         ELSE e.extract_result:response:skills END  AS skills,
    CASE WHEN e.extract_result:response:certifications::STRING = 'None' THEN NULL
         ELSE e.extract_result:response:certifications END  AS certifications,
    CASE WHEN e.extract_result:response:achievements::STRING = 'None' THEN NULL
         ELSE e.extract_result:response:achievements END  AS achievements,
    CASE WHEN e.extract_result:response:languages::STRING = 'None' THEN NULL
         ELSE e.extract_result:response:languages END  AS languages,
    e.full_text,
    e.extract_result                   AS raw_json
  FROM extracted e
)
SELECT
  p.EMPLOYEE_ID,
  p.PERIOD,
  p.skills,
  p.certifications,
  p.achievements,
  p.languages,
  -- Cortex Search 用の統合プロファイルテキストを生成
  e.LAST_NAME || e.FIRST_NAME || ' (' || e.GRADE || ') ' ||
  d.DEPT_NAME || ' | ' ||
  p.full_text AS PROFILE_TEXT,
  p.raw_json
FROM parsed p
JOIN EMPLOYEES  e ON p.EMPLOYEE_ID = e.EMPLOYEE_ID
JOIN DEPARTMENTS d ON e.DEPT_ID = d.DEPT_ID;

-- 結果確認
SELECT
  ep.EMPLOYEE_ID,
  e.LAST_NAME || e.FIRST_NAME AS NAME,
  ep.PERIOD,
  ep.SKILLS,
  ep.ACHIEVEMENTS
FROM EMPLOYEE_PROFILES ep
JOIN EMPLOYEES e ON ep.EMPLOYEE_ID = e.EMPLOYEE_ID
ORDER BY ep.EMPLOYEE_ID, ep.PERIOD
LIMIT 20;
