# HR Intelligence — Streamlit in Snowflake

HR SaaS から CSV エクスポートしたデータを Snowflake に取り込み、Cortex AI・Cortex Search・Cortex Analyst・Cortex Agent を活用した人事分析デモアプリです。

**Snowsight（ブラウザ）のみでセットアップ可能**。追加ツールのインストール不要。

---

## アーキテクチャ

```
┌──────────────────────────────────────────────────────────┐
│  ① データ取り込み層                                        │
│  CSV → Internal Stage → COPY INTO        │
│                  （Scheduled Task で自動化可能）           │
└───────────────────────┬──────────────────────────────────┘
                        ↓
┌──────────────────────────────────────────────────────────┐
│  ② データベース層（Snowflake テーブル）                    │
│  DEPARTMENTS / EMPLOYEES / GOALS_RAW / EMPLOYEE_PROFILES │
└───────────────────────┬──────────────────────────────────┘
                        ↓
┌──────────────────────────────────────────────────────────┐
│  ③ AI 処理層                                              │
│  Cortex AI (AI_EXTRACT)  → スキル・実績を構造化           │
│  Cortex Search           → セマンティック検索インデックス  │
│  Semantic View           → ビジネス定義（Cortex Analyst用）│
│  Cortex Analyst          → 自然言語 → SQL                 │
│  Cortex Agent            → Search + Analyst を統合        │
└───────────────────────┬──────────────────────────────────┘
                        ↓
┌──────────────────────────────────────────────────────────┐
│  ④ アプリケーション層                                      │
│  Streamlit in Snowflake（ブラウザで動作）                  │
└──────────────────────────────────────────────────────────┘
```

---

## ファイル構成

```
hr_intelligence_sis/
├── README.md
├── .gitignore
├── data/
│   ├── departments.csv         # 部署マスタ（サンプル）
│   ├── employees.csv           # 従業員マスタ（サンプル 20 名）
│   └── goals_raw.csv           # 目標管理シート（サンプル）
├── sql/
│   ├── 00_setup.sql            # DB・スキーマ・WH・Stage 作成
│   ├── 01_create_tables.sql    # テーブル定義
│   ├── 02_load_data.sql        # COPY INTO でデータ投入
│   ├── 03_cortex_extract.sql   # AI_EXTRACT でスキル構造化
│   ├── 04_cortex_search.sql    # Cortex Search サービス作成
│   ├── 05_semantic_view.sql    # Semantic View 作成
│   └── 99_teardown.sql         # クリーンアップ
├── streamlit/
│   └── app.py                  # Streamlit in Snowflake アプリ
└── semantic_models/
    └── hr_semantic_view.yaml   # Cortex Analyst 用セマンティックモデル
```

---

## セットアップ手順

### 前提条件

- Snowflake アカウント（Business Critical エディション推奨）
- Cortex AI 機能が有効なリージョン（AWS us-east-1 など）
- ACCOUNTADMIN または相当の権限

> **Snowsight のみで完結します。** CLI・Python・Node.js のインストールは不要です。

---

### Step 1: Snowsight にログイン

`https://app.snowflake.com` にアクセスし、アカウントにログインします。

---

### Step 2: SQL スクリプトを実行（00 → 05 の順）

Snowsight 左メニュー「Projects > Worksheets」から新しいワークシートを開き、以下の順に SQL ファイルの内容をコピー＆実行してください。

| ファイル | 内容 |
|---|---|
| `sql/00_setup.sql` | DB・スキーマ・ウェアハウス・Stage 作成 |
| `sql/01_create_tables.sql` | テーブル作成 |

---

### Step 3: CSV ファイルを Stage にアップロード

1. Snowsight 左メニュー「Horizon Catalog >  カタログ > データベースエクスプローラー」を開く
2. `HR_INTELLIGENCE > PILOT > ステージ > HR_STAGE` を選択
3. 右上「+ ファイル」ボタンから以下の 3 ファイルをアップロード:
   - `data/departments.csv`
   - `data/employees.csv`
   - `data/goals_raw.csv`
4. **加えて** `semantic_models/hr_semantic_view.yaml` もアップロード（Cortex Agent 用）

---

### Step 4: データ投入と AI 処理

ワークシートに戻り、残りの SQL を順番に実行します。

| ファイル | 内容 | 備考 |
|---|---|---|
| `sql/02_load_data.sql` | COPY INTO でデータ取り込み | — |
| `sql/03_cortex_extract.sql` | AI_EXTRACT でスキル構造化 | 数分かかります |
| `sql/04_cortex_search.sql` | Cortex Search サービス作成 | — |
| `sql/05_semantic_view.sql` | Semantic View 作成（任意） | Cortex Analyst 用 |
| `sql/06_create_agent.sql` | Cortex Agent 作成 | **必須** |

---

### Step 5: Streamlit アプリを作成

> **注意**: このアプリは Cortex Agent REST API を使用するため、**コンテナランタイム**で実行する必要があります。

#### アプリの作成

1. Snowsight 左メニュー「Projects > Streamlit」を開く
2. 右上「+ Streamlit App」をクリック
3. 設定:
   - **App name**: `HR Intelligence`
   - **Database**: `HR_INTELLIGENCE`
   - **Schema**: `PILOT`
   - **Python環境**: `コンテナで実行`
   - **クエリウェアハウス**: `HR_WH`
4. エディタが開いたら、`streamlit/app.py` の内容をすべてコピー＆ペースト
5. 右上「Run」をクリック

---

### Step 6: 動作確認

アプリが起動したら、以下の機能を確認します。

| ページ | 確認内容 |
|---|---|
| 🏢 組織ダッシュボード | 部署別人数・評価スコアが表示されること |
| 🔍 人材検索 | 「Python 機械学習」などで検索し結果が返ること |
| 👤 個人詳細 | 社員を選択しスキル・目標履歴が表示されること |
| 🤖 AI アシスタント | 「評価スコアが高い社員は？」などの質問に回答すること |

---

## 本番運用

### 短期（推奨）: 手動 CSV + COPY INTO

1. CSV エクスポート
2. Snowsight Stage にアップロード
3. `02_load_data.sql` の COPY INTO を実行

### 中期: Scheduled Task による自動化

`02_load_data.sql` の末尾にコメントアウトされた `CREATE TASK` を有効化すると、指定スケジュールで自動取り込みが可能です。

```sql
-- 毎週月曜 2:00 JST に自動実行
CREATE OR REPLACE TASK LOAD_GOALS_TASK
  WAREHOUSE = HR_WH
  SCHEDULE  = 'USING CRON 0 2 * * 1 Asia/Tokyo'
AS
COPY INTO GOALS_RAW (...) FROM @HR_STAGE/goals_raw.csv ...;

ALTER TASK LOAD_GOALS_TASK RESUME;
```

### 長期: REST API / SFTP 連携

API または SFTP 機能を使い、External Stage（S3/Azure Blob）経由で Snowpipe による自動取り込みに移行できます。

---

## トラブルシューティング

### Cortex Agent で「Analyst tool is missing an execution environment」エラーが出る

Cortex Agent の Cortex Analyst ツールにウェアハウスが設定されていない場合に発生します。

**対処方法（Snowsight GUI から設定）:**

1. Snowsight 左メニュー「AI & ML > エージェント」を開く
2. `HR_AGENT` を選択
3. 「編集」> 「ツール」タブを開き、`hr_analyst`（Cortex Analyst）の設定を編集
4. **Warehouse** フィールドに `HR_WH` を設定して保存

---

## より高度な実装を検討する場合

このリポジトリはシンプルな入門デモです。より本格的な HR インテリジェンス アプリケーションを構築する場合は、以下のリポジトリを参照してください。

- [sfc-gh-ryoshida/hr_demo](https://github.com/sfc-gh-ryoshida/hr_demo)

---

## クリーンアップ

デモ環境を削除する場合は `sql/99_teardown.sql` を実行してください。

---

## ライセンス

このリポジトリはデモ目的で提供されています。
本番環境への適用にあたっては Snowflake の利用規約に従ってください。