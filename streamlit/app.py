"""
HR Intelligence - Streamlit in Snowflake
=========================================
三洋化成工業 パイロット版

アーキテクチャ:
  CSV (HR システム)
  → Internal Stage → COPY INTO → Snowflake テーブル
  → Cortex AI (AI_EXTRACT) → EMPLOYEE_PROFILES
  → Cortex Search / Semantic View / Cortex Analyst
  → Cortex Agent → このアプリ
"""

import streamlit as st
import pandas as pd
import json
import os
import requests
from snowflake.snowpark.context import get_active_session

# ──────────────────────────────────────────
# 定数
# ──────────────────────────────────────────
DB     = "HR_INTELLIGENCE"
SCHEMA = "PILOT"
SEARCH_SERVICE = f"{DB}.{SCHEMA}.EMPLOYEE_SEARCH"

# Snowsight GUI で作成した Cortex Agent 名
AGENT_NAME = "HR_AGENT"

# ──────────────────────────────────────────
# ページ設定
# ──────────────────────────────────────────
st.set_page_config(
    page_title="HR Intelligence",
    page_icon="👥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ──────────────────────────────────────────
# セッション取得
# ──────────────────────────────────────────
@st.cache_resource
def get_session():
    return get_active_session()

session = get_session()

# ──────────────────────────────────────────
# ユーティリティ
# ──────────────────────────────────────────
@st.cache_data(ttl=300)
def run_query(sql: str) -> pd.DataFrame:
    return session.sql(sql).to_pandas()


def get_api_headers() -> dict:
    """Snowflake REST API 用ヘッダー（コンテナランタイム SiS 対応）

    Container SiS の /snowflake/session/token は OAuth アクセストークンのため
    Authorization: Bearer <token> + X-Snowflake-Authorization-Token-Type: OAUTH を使用する。
    """
    with open("/snowflake/session/token") as f:
        token = f.read().strip()
    return {
        "Authorization": f"Bearer {token}",
        "X-Snowflake-Authorization-Token-Type": "OAUTH",
        "Content-Type": "application/json",
    }


def get_api_host() -> str:
    """Snowflake REST API ホスト名（コンテナランタイム SiS 対応）"""
    return os.environ.get("SNOWFLAKE_HOST", "")


def cortex_search(query: str, columns: list, limit: int = 10, filters: dict = None) -> list:
    """Cortex Search を SQL 関数経由で呼び出す（REST API 不要）"""
    payload = {"query": query, "columns": columns, "limit": limit}
    if filters:
        payload["filter"] = filters
    payload_str = json.dumps(payload, ensure_ascii=False)
    try:
        result = session.sql(
            f"SELECT SNOWFLAKE.CORTEX.SEARCH_PREVIEW('{SEARCH_SERVICE}', $$"
            + payload_str
            + "$$) AS R"
        ).collect()[0][0]
        if isinstance(result, str):
            return json.loads(result).get("results", [])
        return (result or {}).get("results", [])
    except Exception as e:
        st.error(f"検索エラー: {e}")
        return []


# ──────────────────────────────────────────
# サイドバー ナビゲーション
# ──────────────────────────────────────────
with st.sidebar:
    st.title("👥 HR Intelligence")
    st.caption("企業A 人事分析パイロット")
    st.divider()

    page = st.radio(
        "ページ",
        options=[
            "🏢 組織ダッシュボード",
            "🔍 人材検索",
            "👤 個人詳細",
            "🤖 AI アシスタント",
        ],
        label_visibility="collapsed",
    )

    st.divider()
    st.caption(f"DB: `{DB}.{SCHEMA}`")


# ══════════════════════════════════════════════════════
# ページ 1: 組織ダッシュボード
# ══════════════════════════════════════════════════════
if page == "🏢 組織ダッシュボード":
    st.title("🏢 組織ダッシュボード")
    st.caption("従業員データのサマリーを表示します")

    # KPI カード
    kpi_df = run_query(f"""
        SELECT
            COUNT(*)                                              AS total_employees,
            COUNT(CASE WHEN GENDER = 'F' THEN 1 END)            AS female_count,
            ROUND(AVG(SALARY) / 10000)                          AS avg_salary_man,
            ROUND(AVG(DATEDIFF('month', HIRE_DATE, CURRENT_DATE()) / 12.0), 1) AS avg_tenure_yr
        FROM {DB}.{SCHEMA}.EMPLOYEES
        WHERE STATUS = 'active'
    """)

    col1, col2, col3, col4 = st.columns(4)
    total = int(kpi_df["TOTAL_EMPLOYEES"].iloc[0])
    female = int(kpi_df["FEMALE_COUNT"].iloc[0])
    col1.metric("在籍社員数", f"{total} 名")
    col2.metric("女性比率", f"{round(female / total * 100)}%", f"{female} 名")
    col3.metric("平均年収", f"{int(kpi_df['AVG_SALARY_MAN'].iloc[0])} 万円")
    col4.metric("平均勤続年数", f"{kpi_df['AVG_TENURE_YR'].iloc[0]} 年")

    st.divider()

    col_left, col_right = st.columns(2)

    # 部署別人数
    with col_left:
        st.subheader("部署別在籍人数")
        dept_df = run_query(f"""
            SELECT d.DEPT_NAME, COUNT(*) AS CNT
            FROM {DB}.{SCHEMA}.EMPLOYEES e
            JOIN {DB}.{SCHEMA}.DEPARTMENTS d ON e.DEPT_ID = d.DEPT_ID
            WHERE e.STATUS = 'active'
            GROUP BY d.DEPT_NAME
            ORDER BY CNT DESC
        """)
        st.bar_chart(dept_df.set_index("DEPT_NAME")["CNT"], height=300)

    # 等級別人数
    with col_right:
        st.subheader("等級別在籍人数")
        grade_order = ["M1", "M2", "S1", "S2", "J1", "J2", "J3"]
        grade_df = run_query(f"""
            SELECT GRADE, COUNT(*) AS CNT
            FROM {DB}.{SCHEMA}.EMPLOYEES
            WHERE STATUS = 'active'
            GROUP BY GRADE
            ORDER BY CNT DESC
        """)
        grade_df["GRADE"] = pd.Categorical(grade_df["GRADE"], categories=grade_order, ordered=True)
        grade_df = grade_df.sort_values("GRADE")
        st.bar_chart(grade_df.set_index("GRADE")["CNT"], height=300)

    # 部署別平均評価スコア
    st.subheader("部署別 平均評価スコア（目標管理シート）")
    score_df = run_query(f"""
        SELECT d.DEPT_NAME,
               ROUND(AVG(g.EVALUATION_SCORE), 2) AS AVG_SCORE,
               COUNT(*)                           AS GOAL_COUNT
        FROM {DB}.{SCHEMA}.GOALS_RAW g
        JOIN {DB}.{SCHEMA}.EMPLOYEES e  ON g.EMPLOYEE_ID = e.EMPLOYEE_ID
        JOIN {DB}.{SCHEMA}.DEPARTMENTS d ON e.DEPT_ID = d.DEPT_ID
        WHERE e.STATUS = 'active'
        GROUP BY d.DEPT_NAME
        ORDER BY AVG_SCORE DESC
    """)
    st.dataframe(score_df, use_container_width=True, hide_index=True)

    # 入社年度別分布
    st.subheader("入社年度別 社員数")
    hire_df = run_query(f"""
        SELECT YEAR(HIRE_DATE) AS HIRE_YEAR, COUNT(*) AS CNT
        FROM {DB}.{SCHEMA}.EMPLOYEES
        WHERE STATUS = 'active'
        GROUP BY HIRE_YEAR
        ORDER BY HIRE_YEAR
    """)
    st.bar_chart(hire_df.set_index("HIRE_YEAR")["CNT"], height=250)


# ══════════════════════════════════════════════════════
# ページ 2: 人材検索
# ══════════════════════════════════════════════════════
elif page == "🔍 人材検索":
    st.title("🔍 人材検索")
    st.caption("Cortex Search によるセマンティック検索 — スキルや経験を自然言語で検索できます")

    query = st.text_input(
        "検索キーワード（例: Python データ分析, プロジェクトマネジメント, 特許 研究開発）",
        placeholder="検索したいスキル・経験・実績を入力してください",
    )

    col_dept, col_grade = st.columns(2)
    with col_dept:
        dept_filter_df = run_query(
            f"SELECT DEPT_NAME FROM {DB}.{SCHEMA}.DEPARTMENTS ORDER BY DEPT_NAME"
        )
        dept_options = ["すべて"] + dept_filter_df["DEPT_NAME"].tolist()
        dept_filter = st.selectbox("部署で絞り込み", dept_options)

    with col_grade:
        grade_filter = st.selectbox(
            "等級で絞り込み",
            ["すべて", "M1", "M2", "S1", "S2", "J1", "J2", "J3"],
        )

    if query:
        with st.spinner("Cortex Search で検索中..."):
            # フィルタ条件
            filters = {}
            if dept_filter != "すべて":
                filters["@eq"] = {"DEPT_NAME": dept_filter}
            if grade_filter != "すべて":
                if filters:
                    filters = {"@and": [filters, {"@eq": {"GRADE": grade_filter}}]}
                else:
                    filters["@eq"] = {"GRADE": grade_filter}

            results = cortex_search(
                query=query,
                columns=["EMPLOYEE_ID", "EMPLOYEE_NAME", "DEPT_NAME", "GRADE",
                         "TITLE", "PROFILE_TEXT", "SKILLS", "ACHIEVEMENTS"],
                limit=10,
                filters=filters if filters else None,
            )

            if not results:
                st.info("検索結果がありませんでした。キーワードを変えてお試しください。")
            else:
                st.success(f"{len(results)} 件見つかりました")
                for r in results:
                    with st.expander(
                        f"**{r.get('EMPLOYEE_NAME', '')}** — {r.get('DEPT_NAME', '')} / {r.get('GRADE', '')}"
                    ):
                        skills = r.get("SKILLS")
                        achievements = r.get("ACHIEVEMENTS")

                        col_s, col_a = st.columns(2)
                        with col_s:
                            st.markdown("**スキル・ツール**")
                            if skills:
                                try:
                                    skills_list = json.loads(skills) if isinstance(skills, str) else skills
                                except (json.JSONDecodeError, TypeError):
                                    skills_list = [skills]
                                for s in skills_list or []:
                                    st.markdown(f"- {s}")
                            else:
                                st.caption("データなし")
                        with col_a:
                            st.markdown("**主な実績**")
                            if achievements:
                                try:
                                    ach_list = json.loads(achievements) if isinstance(achievements, str) else achievements
                                except (json.JSONDecodeError, TypeError):
                                    ach_list = [achievements]
                                for a in ach_list or []:
                                    st.markdown(f"- {a}")
                            else:
                                st.caption("データなし")

                        st.caption(r.get("PROFILE_TEXT", "")[:300] + "...")


# ══════════════════════════════════════════════════════
# ページ 3: 個人詳細
# ══════════════════════════════════════════════════════
elif page == "👤 個人詳細":
    st.title("👤 個人詳細")
    st.caption("社員のプロフィール・スキル・目標履歴を表示します")

    # 社員選択
    emp_df = run_query(f"""
        SELECT EMPLOYEE_ID,
               EMPLOYEE_CODE || ' - ' || LAST_NAME || FIRST_NAME AS DISPLAY_NAME
        FROM {DB}.{SCHEMA}.EMPLOYEES
        WHERE STATUS = 'active'
        ORDER BY EMPLOYEE_ID
    """)
    options = dict(zip(emp_df["DISPLAY_NAME"], emp_df["EMPLOYEE_ID"]))
    selected = st.selectbox("社員を選択", list(options.keys()))
    emp_id = options[selected]

    if emp_id:
        # 基本情報
        info_df = run_query(f"""
            SELECT e.EMPLOYEE_CODE, e.LAST_NAME || e.FIRST_NAME AS NAME,
                   e.GENDER, e.GRADE, e.TITLE,
                   d.DEPT_NAME, e.HIRE_DATE, e.SALARY,
                   DATEDIFF('year', e.HIRE_DATE, CURRENT_DATE()) AS TENURE_YEARS,
                   m.LAST_NAME || m.FIRST_NAME AS MANAGER_NAME
            FROM {DB}.{SCHEMA}.EMPLOYEES e
            JOIN {DB}.{SCHEMA}.DEPARTMENTS d ON e.DEPT_ID = d.DEPT_ID
            LEFT JOIN {DB}.{SCHEMA}.EMPLOYEES m ON e.MANAGER_ID = m.EMPLOYEE_ID
            WHERE e.EMPLOYEE_ID = {emp_id}
        """)
        r = info_df.iloc[0]

        col_info, col_skills = st.columns([1, 2])

        with col_info:
            st.subheader(r["NAME"])
            st.markdown(f"""
| 項目 | 内容 |
|------|------|
| 社員コード | `{r['EMPLOYEE_CODE']}` |
| 部署 | {r['DEPT_NAME']} |
| 役職 | {r['TITLE']} |
| 等級 | {r['GRADE']} |
| 上司 | {r['MANAGER_NAME'] or '―'} |
| 入社日 | {r['HIRE_DATE']} |
| 勤続年数 | {r['TENURE_YEARS']} 年 |
| 年収 | {int(r['SALARY'] / 10000)} 万円 |
""")

        with col_skills:
            # AI 抽出スキルプロファイル
            profile_df = run_query(f"""
                SELECT PERIOD, SKILLS, CERTIFICATIONS, ACHIEVEMENTS, LANGUAGES
                FROM {DB}.{SCHEMA}.EMPLOYEE_PROFILES
                WHERE EMPLOYEE_ID = {emp_id}
                ORDER BY PERIOD DESC
                LIMIT 1
            """)

            if not profile_df.empty:
                st.subheader("AI 抽出スキルプロファイル")
                p = profile_df.iloc[0]

                def parse_array(val):
                    if val is None:
                        return []
                    if isinstance(val, str):
                        try:
                            return json.loads(val)
                        except Exception:
                            return [val]
                    return list(val) if val else []

                skills = parse_array(p["SKILLS"])
                certs  = parse_array(p["CERTIFICATIONS"])
                langs  = parse_array(p["LANGUAGES"])
                achs   = parse_array(p["ACHIEVEMENTS"])

                tab_s, tab_c, tab_l, tab_a = st.tabs(
                    ["🛠️ スキル", "📜 資格", "💻 言語/ツール", "🏆 実績"]
                )
                with tab_s:
                    for s in skills or ["データなし"]:
                        st.markdown(f"- {s}")
                with tab_c:
                    for c in certs or ["データなし"]:
                        st.markdown(f"- {c}")
                with tab_l:
                    for l in langs or ["データなし"]:
                        st.markdown(f"- {l}")
                with tab_a:
                    for a in achs or ["データなし"]:
                        st.markdown(f"- {a}")
            else:
                st.info("AI プロファイルがまだ作成されていません（03_cortex_extract.sql を実行してください）")

        # 目標管理履歴
        st.divider()
        st.subheader("目標管理履歴（HR システム）")
        goals_df = run_query(f"""
            SELECT PERIOD, GOAL_TITLE, ACHIEVEMENT_COMMENT, EVALUATION_SCORE, SUBMITTED_AT
            FROM {DB}.{SCHEMA}.GOALS_RAW
            WHERE EMPLOYEE_ID = {emp_id}
            ORDER BY PERIOD DESC, SUBMITTED_AT DESC
        """)

        if goals_df.empty:
            st.info("目標管理データがありません")
        else:
            for _, g in goals_df.iterrows():
                score = g["EVALUATION_SCORE"]
                score_stars = "⭐" * int(round(score)) if pd.notna(score) else ""
                with st.expander(f"**{g['PERIOD']}** — {g['GOAL_TITLE']}  {score_stars}"):
                    st.markdown(f"**達成コメント:** {g['ACHIEVEMENT_COMMENT'] or '未記入'}")
                    if pd.notna(score):
                        st.markdown(f"**評価スコア:** {score} / 5.0")


# ══════════════════════════════════════════════════════
# ページ 4: AI アシスタント
# ══════════════════════════════════════════════════════
elif page == "🤖 AI アシスタント":
    st.title("🤖 AI アシスタント")
    st.caption(
        "Cortex Agent が Cortex Search（人材検索）と Cortex Analyst（データ分析）を組み合わせて回答します"
    )

    # 使用例
    with st.expander("💡 質問例"):
        st.markdown("""
- Python や機械学習のスキルを持つ社員を探して
- 研究開発部門で評価スコアが高い社員は誰ですか？
- 部署ごとの平均評価スコアを教えて
- 勤続年数が長い社員の傾向を分析して
- 特許出願の実績がある社員を教えて
        """)

    # チャット履歴の初期化
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    if "agent_messages" not in st.session_state:
        st.session_state.agent_messages = []

    # 過去の会話を表示
    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # ユーザー入力
    user_input = st.chat_input("人事に関する質問を入力してください...")

    if user_input:
        # ユーザーメッセージを表示
        with st.chat_message("user"):
            st.markdown(user_input)
        st.session_state.chat_history.append({"role": "user", "content": user_input})

        # Cortex Agent で回答生成
        with st.chat_message("assistant"):
            with st.spinner("Cortex Agent が分析中..."):
                try:
                    host    = get_api_host()
                    headers = get_api_headers()

                    # エージェントメッセージ履歴を構築
                    # 直前が user の場合（エラー後リトライ）は置き換えて連続を防ぐ
                    user_msg = {"role": "user", "content": [{"type": "text", "text": user_input}]}
                    if (st.session_state.agent_messages
                            and st.session_state.agent_messages[-1]["role"] == "user"):
                        st.session_state.agent_messages[-1] = user_msg
                    else:
                        st.session_state.agent_messages.append(user_msg)

                    payload = {
                        "messages": st.session_state.agent_messages,
                    }

                    call_headers = {**headers, "Accept": "text/event-stream"}
                    resp = requests.post(
                        f"https://{host}/api/v2/databases/{DB}/schemas/{SCHEMA}/agents/{AGENT_NAME}:run",
                        headers=call_headers,
                        json=payload,
                        timeout=120,
                        stream=True,
                    )
                    resp.raise_for_status()
                    resp.encoding = "utf-8"

                    # SSE ストリーミングレスポンスをパース
                    answer_chunks = []
                    sql_queries   = []
                    last_msg      = None
                    current_event = None
                    raw_lines_debug = []

                    for raw_line in resp.iter_lines(decode_unicode=True):
                        raw_lines_debug.append(repr(raw_line))
                        if not raw_line:
                            continue
                        line = raw_line.strip()
                        if not line:
                            continue

                        if line.startswith("event:"):
                            current_event = line[6:].strip()
                            continue

                        if not line.startswith("data:"):
                            continue
                        data_str = line[5:].strip()
                        if not data_str:
                            continue
                        if data_str == "[DONE]":
                            break
                        try:
                            data = json.loads(data_str)
                        except json.JSONDecodeError:
                            continue

                        if not isinstance(data, dict):
                            continue

                        if current_event == "response.text.delta":
                            text = data.get("text", "")
                            if text:
                                answer_chunks.append(text)

                        elif current_event == "response":
                            last_msg = data
                            if not answer_chunks:
                                for c in data.get("content", []):
                                    if c.get("type") == "text":
                                        answer_chunks.append(c.get("text", ""))
                            for c in data.get("content", []):
                                if c.get("type") == "tool_result":
                                    tool_result = c.get("tool_result", {})
                                    for ci in tool_result.get("content", []):
                                        if ci.get("type") == "json":
                                            sql = ci.get("json", {}).get("sql")
                                            if sql:
                                                sql_queries.append(sql)

                        elif current_event == "done":
                            break

                    answer = "".join(answer_chunks).strip()

                    if last_msg:
                        assistant_content = last_msg.get("content", [])
                        st.session_state.agent_messages.append({
                            "role": "assistant",
                            "content": assistant_content if assistant_content else [{"type": "text", "text": answer}],
                        })

                    if not answer:
                        answer = "（回答を取得できませんでした）"
                        # デバッグ: 実際に受信した SSE ラインを表示
                        with st.expander("🔍 デバッグ: SSE 生ログ（最大50行）"):
                            st.code("\n".join(raw_lines_debug[:50]))

                    st.markdown(answer)
                    st.session_state.chat_history.append(
                        {"role": "assistant", "content": answer}
                    )

                    # Cortex Analyst が SQL を生成した場合は実行して表示
                    for sql in sql_queries:
                        with st.expander("📊 生成された SQL"):
                            st.code(sql, language="sql")
                            try:
                                st.dataframe(
                                    session.sql(sql).to_pandas(),
                                    use_container_width=True,
                                )
                            except Exception as sql_e:
                                st.warning(f"SQL 実行エラー: {sql_e}")

                except requests.exceptions.HTTPError as e:
                    # エラー時は追加した user メッセージをロールバック
                    if (st.session_state.agent_messages
                            and st.session_state.agent_messages[-1]["role"] == "user"):
                        st.session_state.agent_messages.pop()
                    st.error(f"API エラー: {e.response.status_code} — {e.response.text[:300]}")
                except Exception as e:
                    if (st.session_state.agent_messages
                            and st.session_state.agent_messages[-1]["role"] == "user"):
                        st.session_state.agent_messages.pop()
                    st.error(f"エラーが発生しました: {e}")

    # 会話クリアボタン
    if st.session_state.chat_history:
        if st.button("🗑️ 会話をリセット", type="secondary"):
            st.session_state.chat_history = []
            st.session_state.agent_messages = []
            st.rerun()
