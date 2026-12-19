from dotenv import load_dotenv
from pathlib import Path
from typing import cast

load_dotenv(Path(__file__).parent.parent / ".env")

from trades import (
    load_trades,
    extract_player_stats_for_comparison,
    get_trade_evaluation,
)

import pandas as pd
import streamlit as st
from analyze import (
    load_data,
    add_efficiency_metrics,
    top_players,
    team_summary,
    player_stats,
    format_player_prompt,
    trade_value_rankings,
    compute_trade_value,
    format_trade_value_prompt,
)

# Groq retired llama-3.1-8b-instant; gpt-oss-120b is the strongest free model on Groq.
# It reasons before answering, so max_tokens has to leave room for that.
GROQ_MODEL = "openai/gpt-oss-120b"

st.set_page_config(page_title="NBA Analytics Lab", layout="wide")
st.title("NBA Analytics Lab")


# ── Data loading ──────────────────────────────────────────────────────────────

@st.cache_data
def get_data():
    df = load_data()
    df = add_efficiency_metrics(df)
    return df

@st.cache_data(show_spinner="Scoring every season (first run takes about a minute)...")
def get_scored():
    # Score all seasons in one pass: _era_normalize groups by SEASON, and
    # progression_bonus needs each player's previous season in the frame.
    return compute_trade_value(get_data())

@st.cache_data
def get_trades():
    return load_trades()

try:
    df = get_data()
except FileNotFoundError as e:
    st.error(str(e))
    st.stop()



# ── Sidebar ───────────────────────────────────────────────────────────────────

st.sidebar.header("Navigation")
view = st.sidebar.radio(
    "View",
    ["Player Lookup", "Top Players", "Team Summary", "Trade Value", "Trade Evaluator"]
)


# ── Player Lookup ─────────────────────────────────────────────────────────────

if view == "Player Lookup":
    st.header("Player Lookup")

    players = sorted(df["PLAYER_NAME"].dropna().unique().tolist())

    if not players:
        st.warning("No players found in dataset")
    else:
        selected = st.selectbox("Choose a player", players)

        if selected is not None:
            try:
                stats_df = player_stats(df, selected)
                st.dataframe(stats_df, use_container_width=True)

                if st.button("Generate AI Summary"):
                    prompt = format_player_prompt(stats_df, selected)

                    with st.spinner("Analyzing..."):
                        from groq import Groq
                        client = Groq()
                        message = client.chat.completions.create(
                            model=GROQ_MODEL,
                            reasoning_effort="low",
                            max_tokens=2000,
                            messages=[{"role": "user", "content": prompt}]
                        )
                        summary = message.choices[0].message.content

                    st.subheader("AI Analysis")
                    st.write(summary)

            except ValueError as e:
                st.warning(str(e))


# ── Top Players ───────────────────────────────────────────────────────────────

elif view == "Top Players":
    st.header("Top Players")

    # season filter
    seasons = ["All seasons"] + sorted(df["SEASON"].unique().tolist(), reverse=True)
    selected_season = st.sidebar.selectbox("Season", seasons)

    filtered_df = df if selected_season == "All seasons" \
        else df[df["SEASON"] == selected_season]

    numeric_cols = filtered_df.select_dtypes(include="number").columns.tolist()

    col1, col2 = st.columns(2)
    with col1:
        stat = st.selectbox("Stat", numeric_cols)
    with col2:
        n = st.slider("Number of players", 5, 25, 10)

    min_games = st.slider("Minimum games played", 1, 82, 20)

    try:
        result = top_players(filtered_df, stat=stat, min_games=min_games, n=n)
        st.dataframe(result, use_container_width=True)
    except ValueError as e:
        st.warning(str(e))


# ── Team Summary ──────────────────────────────────────────────────────────────

elif view == "Team Summary":
    st.header("Team Summary")

    seasons = ["All seasons"] + sorted(df["SEASON"].unique().tolist(), reverse=True)
    selected_season = st.sidebar.selectbox("Season", seasons)

    filtered_df = df if selected_season == "All seasons" \
        else df[df["SEASON"] == selected_season]

    try:
        summary = team_summary(filtered_df)
        st.dataframe(summary, use_container_width=True)
    except ValueError as e:
        st.warning(str(e))


# ── Trade Value ───────────────────────────────────────────────────────────────

elif view == "Trade Value":
    st.header("Trade Value Rankings")

    st.caption(
         "Era-normalized scores — players judged against their contemporaries. "
        "trade_score = current value | upside_score = future value | "
        "combined_value = weighted blend of both + trajectory."
    )

    seasons = sorted(df["SEASON"].unique().tolist(), reverse=True)
    tier_options = [
        "All Tiers", "Superstar", "All-Star",
        "Quality Starter", "Solid Role Player",
        "Role Player", "Minimum Contract"
    ]

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        selected_season = st.selectbox("Season", seasons)
    with col2:
        selected_tier = st.selectbox("Tier filter", tier_options)
    with col3:
        min_gp = st.slider("Min games played", 1, 82, 20)
    with col4:
        sort_options = {"Combined value (recommended)": "combined_value", 
                        "Current trade score": "trade_score",
                        "Upside/future value": "upside_score"
                        }
        sort_label = st.selectbox("Sort by", list(sort_options.keys()))
        sort_col = sort_options[sort_label]                         

    try:
        tier_filter = None if selected_tier == "All Tiers" else selected_tier

        rankings = trade_value_rankings(
            df,
            season=str(selected_season),
            tier=tier_filter if tier_filter else "",
            min_games=min_gp,
            n=50,
            sort_by=sort_col
        )

        # summary metrics at the top
        if not rankings.empty:
            st.subheader(f"Top players — {selected_season}")

            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Players shown", len(rankings))
            with col2:
                if "stars" in rankings.columns:
                    # show the top rated player's stars
                    top_player = rankings.iloc[0]
                    st.metric(
                        "Top rated",
                        f"{top_player.get('PLAYER_NAME', '')} {top_player.get('stars', '')}"
                    )
            with col3:
                if "trade_score" in rankings.columns:
                    st.metric("Avg trade score", f"{rankings['trade_score'].mean():.1f}")
            with col4:
                if "tier" in rankings.columns:
                    top_tier = rankings["tier"].value_counts().index[0]
                    st.metric("Most common tier", top_tier)

        st.dataframe(rankings, use_container_width=True)

        # pick value reference guide below the table
        st.subheader("Pick Value Reference")
        st.caption("How to read the pick_value column — approximate trade cost based on score + age")

        # display as a clean reference table
        import pandas as pd
        reference = pd.DataFrame({
            "Stars":    ["★★★★★", "★★★★☆", "★★★☆☆", "★★☆☆☆", "★☆☆☆☆"],
            "Tier":     ["Superstar", "All-Star", "Quality Starter", "Role Player", "Depth"],
            "Young (≤23)":  [
                "2-3 unprotected firsts + All-Star",
                "1-2 firsts + quality starter",
                "1 first or 2 seconds + player",
                "1-2 second round picks",
                "1 late second",
            ],
            "Prime (24-27)": [
                "2 unprotected firsts + quality starter",
                "1 unprotected first + role players",
                "1 protected first or 2 seconds",
                "1 second round pick",
                "expiring contract",
            ],
            "Veteran (28-31)": [
                "1-2 firsts + multiple pieces",
                "1 first (possibly protected)",
                "1-2 second round picks",
                "1 late second or filler",
                "waiver / buyout candidate",
            ],
        })
        st.dataframe(reference, use_container_width=True, hide_index=True)

        # tier distribution
        if "tier" in rankings.columns:
            st.subheader("Tier Distribution")
            tier_order = [
                "Superstar", "All-Star", "Quality Starter",
                "Solid Role Player", "Role Player", "Minimum Contract"
            ]

            tier_counts = rankings["tier"].value_counts()
            st.bar_chart(tier_counts)

        # AI analysis for selected player
        st.subheader("AI Trade Analysis")

        if not rankings.empty and "PLAYER_NAME" in rankings.columns:
            player_names = rankings["PLAYER_NAME"].tolist()
            selected_player = st.selectbox("Pick a player to analyze", player_names)

            if st.button("Generate Trade Analysis"):
                player_row = rankings[
                    rankings["PLAYER_NAME"] == selected_player
                ].iloc[0].to_dict()

                prompt = format_trade_value_prompt(player_row)

                with st.spinner("Analyzing trade value..."):
                    from groq import Groq
                    client = Groq()
                    message = client.chat.completions.create(
                        model=GROQ_MODEL,
                        reasoning_effort="low",
                        max_tokens=2000,
                        messages=[{"role": "user", "content": prompt}]
                    )
                    analysis = message.choices[0].message.content

                st.write(analysis)

    except Exception as e:
        st.error(f"Error computing trade value: {e}")
        st.exception(e)  # shows full traceback in dev — remove before sharing
# ── Trade Evaluator ───────────────────────────────────────────────────────────

elif view == "Trade Evaluator":
    st.header("Trade Evaluator")
    st.caption(
        "Select a player to find comparable historical trades and get an "
        "AI-powered assessment of their realistic market value."
    )

    # ── Load trade database ───────────────────────────────────────────────────
    try:
        trades_df = get_trades()
    except FileNotFoundError as e:
        st.error(str(e))
        st.stop()

    # ── Player selection ──────────────────────────────────────────────────────
    col1, col2 = st.columns(2)
    with col1:
        players = sorted(df["PLAYER_NAME"].dropna().unique().tolist())
        selected_player = st.selectbox("Select player to evaluate", players)

    with col2:
        if "SEASON" in df.columns:
            player_seasons = sorted(
                df[df["PLAYER_NAME"] == selected_player]["SEASON"]
                .unique()
                .tolist(),
                reverse=True
            )
            selected_season = st.selectbox("Season", player_seasons)
        else:
            selected_season = None

    if selected_player is None:
        st.warning("Please choose a player to evaluate.")
        st.stop()

    selected_player_str: str = selected_player

    # ── Pull player stats ─────────────────────────────────────────────────────
    try:
        player_stats_dict = extract_player_stats_for_comparison(
            df, selected_player_str, selected_season
        )
    except ValueError as e:
        st.error(str(e))
        st.stop()

    # ── Get trade score for this player from existing model ───────────────────
    # Look the player up in the dataset scored as a whole, so each stat is
    # normalized against every player in that season. Scoring only this
    # player's row would compare him to himself (every stat -> 0.5).
    scored_all = get_scored()
    scored_df = cast(pd.DataFrame, scored_all.loc[scored_all["PLAYER_NAME"] == selected_player_str])
    if selected_season:
        scored_df = cast(pd.DataFrame, scored_df.loc[scored_df["SEASON"] == selected_season])
    if not scored_df.empty:
        top_row = scored_df.iloc[0]
        player_tier = str(top_row.get("tier", "Unknown"))
        player_trade_score = float(top_row.get("trade_score", 0))
        player_upside_score = float(top_row.get("upside_score", 0))
        player_stars = str(top_row.get("stars", ""))
        player_pick_value = str(top_row.get("pick_value", ""))
    else:
        player_tier = "Unknown"
        player_trade_score = 0.0
        player_upside_score = 0.0
        player_stars = ""
        player_pick_value = ""

    # ── Player summary card ───────────────────────────────────────────────────
    st.subheader(f"{selected_player} — {selected_season}")

    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.metric("PPG", f"{player_stats_dict['pts']:.1f}")
    with col2:
        st.metric("RPG", f"{player_stats_dict['reb']:.1f}")
    with col3:
        st.metric("APG", f"{player_stats_dict['ast']:.1f}")
    with col4:
        net_rating = player_stats_dict["net_rating"]
        st.metric("NET RTG", f"{net_rating:+.1f}" if net_rating is not None else "N/A")
    with col5:
        st.metric("TS%", f"{player_stats_dict['ts_pct']:.1%}")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Tier", player_tier)
    with col2:
        st.metric("Stars", player_stars)
    with col3:
        st.metric("Model pick value", player_pick_value)

    st.divider()

    # ── Find comparable trades ────────────────────────────────────────────────
    st.subheader("Most Comparable Historical Trades")
    st.caption(
        "Players with similar stats, age, and efficiency at the time of their trade. "
        "Sorted by similarity — closest match first."
    )

    comparables, prompt = get_trade_evaluation(
        player_name=selected_player,
        player_stats=player_stats_dict,
        player_tier=player_tier,
        player_trade_score=player_trade_score,
        player_upside_score=player_upside_score,
        trades_df=trades_df,
        n_comparables=5,
    )

    display_comp_cols = [c for c in [
        "main_player", "season", "player_age",
        "pts", "reb", "ast", "net_rating",
        "first_round_picks", "second_round_picks", "notable_players_paid",
        "contract_situation", "acquiring_situation", "context"
    ] if c in comparables.columns]

    st.dataframe(
        comparables[display_comp_cols].rename(columns={
            "main_player": "Player",
            "season": "Season",
            "player_age": "Age",
            "pts": "PPG",
            "reb": "RPG",
            "ast": "APG",
            "net_rating": "NET RTG",
            "first_round_picks": "1st Rd Picks",
            "second_round_picks": "2nd Rd Picks",
            "notable_players_paid": "Players Given",
            "contract_situation": "Contract",
            "acquiring_situation": "Team Situation",
            "context": "Context",
        }),
        use_container_width=True,
        hide_index=True,
    )

    st.divider()

    # ── AI evaluation ─────────────────────────────────────────────────────────
    st.subheader("AI Trade Evaluation")
    st.caption(
        "AI reasons from the comparable trades above — "
        "not just a formula, but actual market precedent."
    )

    if st.button("Generate Trade Evaluation", type="primary"):
        with st.spinner("Analyzing comparable trades..."):
            from groq import Groq
            client = Groq()
            message = client.chat.completions.create(
                model=GROQ_MODEL,
                reasoning_effort="low",
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}]
            )
            evaluation = message.choices[0].message.content

        st.write(evaluation)

        with st.expander("Show prompt sent to AI"):
            st.text(prompt)
