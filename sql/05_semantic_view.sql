-- ============================================================
-- 05_semantic_view.sql
-- Semantic View の作成（Cortex Analyst 用）
-- 自然言語クエリ → SQL を可能にするビジネス定義を付与する
-- ============================================================

USE WAREHOUSE HR_WH;
USE DATABASE HR_INTELLIGENCE;
USE SCHEMA PILOT;

CREATE OR REPLACE SEMANTIC VIEW HR_SEMANTIC_VIEW

  TABLES (
    employees    AS HR_INTELLIGENCE.PILOT.EMPLOYEES    PRIMARY KEY (EMPLOYEE_ID),
    departments  AS HR_INTELLIGENCE.PILOT.DEPARTMENTS  PRIMARY KEY (DEPT_ID),
    goals        AS HR_INTELLIGENCE.PILOT.GOALS_RAW    PRIMARY KEY (GOAL_ID)
  )

  RELATIONSHIPS (
    employees   (DEPT_ID)      REFERENCES departments,
    goals       (EMPLOYEE_ID)  REFERENCES employees
  )

  -- ファクト（数値）: DIMENSIONS より前に定義する必要あり
  FACTS (
    -- 従業員
    employees.salary          AS SALARY
      WITH SYNONYMS = ('給与', '年収', '給料')
      COMMENT = '年収（円）',

    employees.tenure_months   AS DATEDIFF('month', HIRE_DATE, CURRENT_DATE())
      WITH SYNONYMS = ('勤続月数', '勤続年数', '在籍期間')
      COMMENT = '勤続月数',

    -- 目標管理
    goals.evaluation_score    AS EVALUATION_SCORE
      WITH SYNONYMS = ('評価スコア', '評価点', 'スコア', '点数')
      COMMENT = '評価スコア（1.0〜5.0）'
  )

  DIMENSIONS (
    -- 従業員マスタ
    employees.employee_id     AS EMPLOYEE_ID
      COMMENT = '社員ID（一意キー）',

    employees.employee_code   AS EMPLOYEE_CODE
      COMMENT = '社員コード（表示用）',

    employees.full_name       AS LAST_NAME || FIRST_NAME
      WITH SYNONYMS = ('名前', '社員名', '氏名')
      COMMENT = '氏名（姓名結合）',

    employees.gender          AS GENDER
      WITH SYNONYMS = ('性別')
      COMMENT = '性別（M=男性, F=女性）',

    employees.dept_id         AS DEPT_ID
      COMMENT = '所属部署ID',

    employees.title           AS TITLE
      WITH SYNONYMS = ('役職', '職位')
      COMMENT = '役職名',

    employees.grade           AS GRADE
      WITH SYNONYMS = ('等級', 'グレード', 'ランク')
      COMMENT = '等級（M1=部長, M2=課長, S1=主任, S2=係長, J1=一般, J2=アソシエイト, J3=新卒）',

    employees.status          AS STATUS
      WITH SYNONYMS = ('在籍状況', '在籍ステータス')
      COMMENT = '在籍状態（active=在籍中, inactive=退職済み）',

    employees.manager_id      AS MANAGER_ID
      COMMENT = '直属上司の社員ID',

    employees.hire_date       AS HIRE_DATE
      WITH SYNONYMS = ('入社日', '入社年月日')
      COMMENT = '入社日',

    -- 部署マスタ
    departments.dept_name     AS DEPT_NAME
      WITH SYNONYMS = ('部署', '部門', '部門名', '組織')
      COMMENT = '部署名',

    departments.dept_code     AS DEPT_CODE
      COMMENT = '部署コード',

    departments.level         AS LEVEL
      WITH SYNONYMS = ('階層', '組織レベル')
      COMMENT = '組織階層レベル（1=本部, 2=部）',

    -- 目標管理
    goals.period              AS PERIOD
      WITH SYNONYMS = ('評価期間', '期', '評価期')
      COMMENT = '評価期間（例: 2025-H1, 2025-H2）',

    goals.goal_title          AS GOAL_TITLE
      WITH SYNONYMS = ('目標名', '目標')
      COMMENT = '目標タイトル',

    goals.submitted_at        AS SUBMITTED_AT
      WITH SYNONYMS = ('提出日')
      COMMENT = '目標提出日'
  )

  METRICS (
    employees.employee_count      AS COUNT(EMPLOYEE_ID)
      WITH SYNONYMS = ('社員数', '人数', '従業員数')
      COMMENT = '在籍社員数',

    employees.avg_salary          AS AVG(SALARY)
      WITH SYNONYMS = ('平均給与', '平均年収', '平均給料')
      COMMENT = '平均年収（円）',

    employees.avg_tenure_months   AS AVG(DATEDIFF('month', HIRE_DATE, CURRENT_DATE()))
      WITH SYNONYMS = ('平均勤続', '平均在籍期間')
      COMMENT = '平均勤続月数',

    goals.avg_evaluation_score    AS AVG(EVALUATION_SCORE)
      WITH SYNONYMS = ('平均評価', '平均スコア', '評価平均')
      COMMENT = '平均評価スコア（1.0〜5.0）',

    goals.goal_count              AS COUNT(GOAL_ID)
      WITH SYNONYMS = ('目標数', '目標件数')
      COMMENT = '目標管理シートの件数'
  )

  COMMENT = 'HR Intelligence パイロット用セマンティックビュー。従業員・部署・目標データを自然言語で分析可能。';

-- 確認
SHOW SEMANTIC VIEWS IN SCHEMA HR_INTELLIGENCE.PILOT;

SELECT 'Semantic View 作成完了' AS STATUS;
