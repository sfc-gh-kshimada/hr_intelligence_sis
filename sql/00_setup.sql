-- ============================================================
-- 00_setup.sql
-- データベース・スキーマ・ウェアハウス・ステージの作成
-- 実行環境: Snowsight (ブラウザ) / ACCOUNTADMIN ロール
-- ============================================================

USE ROLE ACCOUNTADMIN;

-- ウェアハウス
CREATE WAREHOUSE IF NOT EXISTS HR_WH
  WAREHOUSE_SIZE = 'XSMALL'
  AUTO_SUSPEND   = 60
  AUTO_RESUME    = TRUE
  COMMENT        = 'HR Intelligence デモ用ウェアハウス';

-- データベース & スキーマ
CREATE DATABASE IF NOT EXISTS HR_INTELLIGENCE;
CREATE SCHEMA IF NOT EXISTS HR_INTELLIGENCE.PILOT;

USE WAREHOUSE HR_WH;
USE DATABASE HR_INTELLIGENCE;
USE SCHEMA PILOT;

-- Internal Stage（CSV アップロード先）
CREATE STAGE IF NOT EXISTS HR_STAGE
  FILE_FORMAT = (
    TYPE             = 'CSV'
    FIELD_OPTIONALLY_ENCLOSED_BY = '"'
    SKIP_HEADER      = 1
    NULL_IF          = ('NULL', 'null', '')
    EMPTY_FIELD_AS_NULL = TRUE
  )
  COMMENT = 'HR システム連携 CSV 受け取り用ステージ';

-- ロール（オプション: 本番運用時に使用）
-- CREATE ROLE IF NOT EXISTS HR_PILOT_ROLE;
-- GRANT USAGE ON WAREHOUSE HR_WH TO ROLE HR_PILOT_ROLE;
-- GRANT ALL ON DATABASE HR_INTELLIGENCE TO ROLE HR_PILOT_ROLE;
-- GRANT ALL ON SCHEMA HR_INTELLIGENCE.PILOT TO ROLE HR_PILOT_ROLE;

SELECT 'セットアップ完了' AS STATUS;
