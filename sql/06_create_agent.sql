-- ============================================================
-- 06_create_agent.sql
-- Cortex Agent 作成
-- ============================================================
-- 前提: 04_cortex_search.sql, 05_semantic_view.sql 実行済み
-- ============================================================

USE WAREHOUSE HR_WH;
USE DATABASE HR_INTELLIGENCE;
USE SCHEMA PILOT;

-- ① Cortex Agent 作成
CREATE OR REPLACE AGENT HR_INTELLIGENCE.PILOT.HR_AGENT
  COMMENT = 'HR Intelligence デモ用エージェント。社員検索・人事分析に対応。'
  FROM SPECIFICATION $$
models:
  orchestration: claude-4-sonnet

instructions:
  response: "日本語で簡潔かつ丁寧に回答してください。数値データはテーブル形式で示してください。"
  orchestration: "社員のスキルや経歴の検索には employee_search を使用してください。部署別集計・評価分析・給与分析などの構造化データ集計には hr_analyst を使用してください。"
  system: "あなたは人事部門をサポートするアシスタントです。従業員データの検索と分析を行います。"
  sample_questions:
    - question: "Python や機械学習のスキルを持つ社員を探して"
      answer: "Cortex Search で該当する社員を検索します。"
    - question: "部署ごとの平均評価スコアを教えて"
      answer: "Cortex Analyst で部署別の評価スコアを集計します。"
    - question: "評価スコアが高い社員は誰ですか？"
      answer: "Cortex Analyst でトップパフォーマーを抽出します。"

tools:
  - tool_spec:
      type: cortex_search
      name: employee_search
      description: "社員のスキル・資格・実績・経歴をセマンティック検索する"
  - tool_spec:
      type: cortex_analyst_text_to_sql
      name: hr_analyst
      description: "部署別集計・評価分析・給与分析など構造化データを自然言語でクエリする"

tool_resources:
  employee_search:
    name: HR_INTELLIGENCE.PILOT.EMPLOYEE_SEARCH
    max_results: "5"
    id_column: EMPLOYEE_ID
  hr_analyst:
    semantic_view: HR_INTELLIGENCE.PILOT.HR_SEMANTIC_VIEW
    warehouse: HR_WH
$$;

-- ② 確認
SHOW AGENTS IN SCHEMA HR_INTELLIGENCE.PILOT;

SELECT 'Cortex Agent 作成完了' AS STATUS;
