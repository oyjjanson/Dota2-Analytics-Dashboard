# %%
import os
import pandas as pd
import config
import psycopg2
import numpy as np
import time

import plotly.express as px
import plotly.graph_objects as go

from datetime import datetime

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

import streamlit as st
from textfunctions import *

from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.cluster import DBSCAN

st.markdown("""
    <style>
        .block-container {
            padding-top: 1rem;
        }
    </style>
""", unsafe_allow_html=True)

fragment_start = time.perf_counter()

def time_measure(time_):
    st.caption(
    f"Full script execution: "
    f"{time.perf_counter() - time_:.3f}s"
    )# 

df = pd.DataFrame()
df_info = pd.DataFrame()

def filter_general(column_string, column_value, df):
    #If not column value is not a list
    if not isinstance(column_value, list):
        column_value = [column_value]

    # List of column values if list
    if column_string == "rank_tier":
        column_value = [list_of_ranks.index(rank)+1 for rank in column_value]
        if isinstance(column_value, list):
            if len(column_value) > 1:
                df = df.groupby("hero_id").agg({
                "localized_name": "first",
                "rank_tier": "first",
                "appearances": "sum",
                "wins": "sum",
                "timestamp": "first"
                }).reset_index()

                total_matches = df["appearances"].sum() / 10
                df["appearance_rate"] = (df["appearances"] / total_matches * 100)

                df["win_rate"] = (df["wins"] / df["appearances"] * 100)

    #st.code(df)

    df_filtered = df[df[column_string].isin(column_value)]

    df_sorted = df_filtered.sort_values(by="win_rate", ascending=False)

    return df_sorted

def filter_UI(ranks,weeks,col1_display=1,col2_display=1):
    col1, col2 = st.columns(2)

    with col1:
        if col1_display==1:
            st.session_state.rank_tier = st.segmented_control(
            "",
            options=ranks,
            default="All",
            key="navigation",
            selection_mode="single"
            )

            if st.session_state.rank_tier is None:
                st.session_state.rank_tier = list_of_ranks
            if st.session_state.rank_tier == "All":
                st.session_state.rank_tier = list_of_ranks

    with col2:
        if col2_display==1:
            st.session_state.timestamp = st.selectbox(
                "",
                weeks
            )

def filter_main(col1_display=1,col2_display=1,metrics_display=1):

    filter_UI(list_of_ranks,list_of_timestamps,col1_display,col2_display)

    df_filtered = pd.DataFrame()

    if col2_display == 1:
        df_filtered = filter_general("timestamp",st.session_state.timestamp,df)

    if col1_display == 1:
        df_filtered = filter_general("rank_tier",st.session_state.rank_tier,df_filtered)

    if metrics_display == 1:

        matches_analysed, highest_hero_wr, highest_hero_appear = stats_summary(df_filtered)

        
        display_containers([
            ("Matches analysed", matches_analysed),
            ("Highest winrate", highest_hero_wr),
            ("Most played", highest_hero_appear)
        ])

    date = datetime.fromtimestamp(st.session_state.timestamp)

    st.code(date)

    df_stats = df_filtered.merge(
    df_info[["id", "icon_url","img_url"]],
    left_on="hero_id",
    right_on="id",
    how="left"
    )

    df_stats = df_stats.sort_values(by="win_rate",ascending=False)

    return df_stats

def filter_main_no_UI():

    df_filtered = filter_general("timestamp",st.session_state.timestamp,df)
    df_filtered = filter_general("rank_tier",st.session_state.rank_tier,df_filtered)

    return df_filtered

def display_containers(metrics):
    cols = st.columns(len(metrics))

    for col, (label, value) in zip(cols, metrics):
        with col:
            tile = col.container(border=True)
            #tile.title(":balloon:")
            tile.metric(label, value, help="Based on the last 3 months of ranked matches.")

def display_top5_image_containers(metrics):

    top_heroes_id = []
    top_heroes_name = []
    
    cols = st.columns(len(metrics))

    for col, (label, value, df_) in zip(cols, metrics):
        top5 = df_.sort_values(
            by="win_rate",
            ascending=False
        ).head(5)
        with col:
            with st.container(border=True):
                rank_tier = int(df_["rank_tier"].agg("mean")) - 1
                rank_name = list_of_ranks[rank_tier]
                st.write(f"{rank_name}")
                icon_cols = st.columns(5)
                for col, (_, row) in zip(icon_cols, top5.iterrows()):
                    with col:
                        st.image(row["icon_url"], use_container_width=True)
                        if row["hero_id"] not in top_heroes_id:
                            top_heroes_id.append(row["hero_id"])
                            top_heroes_name.append(row["localized_name"])
    
    test = top_heroes_id[0]

    hero_df = df[df["hero_id"]==test]

    st.write(hero_df)
    st.write(df)

print(config.START_TIME_)

# Load environment variables
load_dotenv()

# Retrieve Neon connection URL
@st.cache_data
def database_connection():
    DATABASE_URL = os.getenv("DATABASE_READ_URL")

    if not DATABASE_URL:
        raise ValueError("DATABASE_READ_URL not found in .env")

    # Create database connection
    engine = create_engine(DATABASE_URL)

    try:
        # Read data from Neon
        with engine.connect() as conn:

            print("Connected user:",
                conn.execute(text("SELECT current_user")).scalar())

            df_stats = pd.read_sql(
                text("SELECT * FROM hero_stats"),
                conn
            )

            #print("\nRetrieved data:")
            #print(df.head())

            print("\nNumber of rows retrieved:", len(df_stats))

            print("Connected user:",
                conn.execute(text("SELECT current_user")).scalar())

            df_info = pd.read_sql(
                text("SELECT * FROM hero_info"),
                conn
            )

            print("\nNumber of rows retrieved:", len(df_info))

        return df_stats, df_info

    except Exception as e:
        print("Database connection failed:", e)
        raise

    finally:
        engine.dispose()


df, df_info = database_connection()
################################ DATAFRAME

#FIND UNIQUE WEEKS
list_of_timestamps = df["timestamp"].unique().tolist()
list_of_timestamps.sort(reverse=True)

#List of ranks
list_of_ranks = ["Herald","Guardian","Crusader","Archon","Legend","Ancient","Divine","All"]

#STATS SUMMARY
#filter_main_no_UI()

def stats_summary(df):
    matches_analysed = int(df['appearances'].sum()/10)

    max_idx_wr = df["win_rate"].idxmax()
    highest_hero_wr = df.loc[max_idx_wr, "localized_name"]

    max_idx_appear = df["appearances"].idxmax()
    highest_hero_appear = df.loc[max_idx_appear, "localized_name"]

    return matches_analysed, highest_hero_wr, highest_hero_appear

################################ START OF STREAMLIT CODE ####################

st.set_page_config(
    page_title="Dota 2 Weekly",
    page_icon="🎮",
    layout="wide"
)

# Sidebar
st.sidebar.title("🎮 Dota 2 Weekly")
st.sidebar.write("Data Analytics Dashboard")

st.sidebar.divider()

#### NAVIGATION PANEL
pages = [
    "Trending Heroes",
    "Hero Statistics",
    "Cluster Diagram",
    "Data Overview",
    "Pipeline Monitoring"
]

for page in pages:
    if st.sidebar.button(page, use_container_width=True):
        st.session_state.page = page

if "page" not in st.session_state:
    st.session_state.page = "Trending Heroes"

##### Main page

################# HERO STATS
if st.session_state.page == "Trending Heroes":
    #def column_create(n):

    def display_trendings(df_):

        no_containers = 7
        rank_tier_discriminant = 3

        list_of_df = []

        for i in list_of_ranks:
            df_temp = filter_general("rank_tier", i, df_)
            list_of_df.append(df_temp)

        top_heroes_id = []
        top_heroes_name = []
        
        cols = st.columns(no_containers)

        for df_curr, col in zip(list_of_df,cols):
            top5 = df_curr.sort_values(
                by="win_rate",
                ascending=False
            ).head(5)
            with col:
                with st.container(border=True):
                    rank_tier = int(df_curr["rank_tier"].agg("mean"))
                    rank_name = list_of_ranks[rank_tier - 1]
                    st.write(f"{rank_name}")
                    icon_cols = st.columns(5)
                    # for col, (_, row) in zip(icon_cols, top5.iterrows()):
                    #     with col:
                    #         st.image(row["icon_url"], use_container_width=True)
                    #         if row["hero_id"] not in top_heroes_id:
                    #             top_heroes_id.append(row["hero_id"])
                    #             top_heroes_name.append(row["localized_name"])
                    for i, (icon_col, (_, row)) in enumerate(zip(icon_cols, top5.iterrows())):
                        with icon_col:
                            st.image(row["icon_url"], use_container_width=True)

                            # CHANGED: Only append top 3 for tiers 1–3
                            if (rank_tier <= rank_tier_discriminant and i < 3) or rank_tier > rank_tier_discriminant:
                                if row["hero_id"] not in top_heroes_id:
                                    top_heroes_id.append(row["hero_id"])
                                    top_heroes_name.append(row["localized_name"])

        
        test = top_heroes_id[0]

        hero_df = df_[df_["hero_id"]==test]

        df_ = df_.sort_values(by="rank_tier", ascending=True)

        df_plot = df_[df_["hero_id"].isin(top_heroes_id)]

        fig = px.line(
            df_plot,
            x="rank_tier",
            y="win_rate",
            color="localized_name",
            markers=True,
            labels={
                "rank_tier": "Rank Tier",
                "win_rate": "Win Rate (%)",
                "localized_name": "Hero"
            }
        )

        st.subheader("Performance By Rank")

        with st.container(border=True):
            st.plotly_chart(fig, use_container_width=True)

        gradients = []

        df_plot_group = df_plot.groupby(["hero_id", "localized_name"])

        #st.code(df_plot.groupby("hero_id"))
        for (hero_id, localized_name), group in df_plot_group:
            slope = np.polyfit(group["rank_tier"], group["win_rate"], 1)[0]

            group_filtered = group[group["rank_tier"] >= rank_tier_discriminant]

            slope_discriminated = np.polyfit(group_filtered["rank_tier"],group_filtered["win_rate"],1)[0]

            win_rate = group.loc[group["rank_tier"] == 7, "win_rate"].iloc[0]

            img_url = group["img_url"].iloc[0]

            gradients.append({
                "hero_id": hero_id,
                "localized_name": localized_name,
                "gradient": slope,
                "gradient_discriminated": slope_discriminated,
                "win_rate": win_rate,
                "img_url": img_url        
            })

        def df_classify(df_,string_):

            df_HRS = df_[df_[string_] >= 0.5]

            df_RC = df_[(df_[string_] < 0.5) & (df_[string_] > -0.5)]

            df_LRS = df_[df_[string_] <= -0.5]

            return df_HRS, df_RC, df_LRS

        df_trends = pd.DataFrame(gradients).sort_values(
        by="gradient",
        ascending=False)

        df_trends_HRS,df_trends_RC,df_trends_LRS = df_classify(df_trends,"gradient")

        df_trends_d = pd.DataFrame(gradients).sort_values(
        by="gradient_discriminated",
        ascending=False)

        df_trends_d_HRS,df_trends_d_RC,df_trends_d_LRS = df_classify(df_trends_d,"gradient_discriminated")
    
        def performance_grad_card(string_,df_):
        #     df_ = pd.DataFrame(gradients).sort_values(
        #             by=string_,
        #             ascending=False)

            for i in range(len(df_)):
                with st.container(border=True):

                    col1, col2, col3 = st.columns([4, 2.5, 1.5])

                    with col1:
                       #st.write(f'**{df_trends["localized_name"].iloc[i]}**')
                        # st.markdown(
                        # '<p style="color: red;"><b>Hello World</b></p>',
                        # unsafe_allow_html=True)
                        st.image(df_["img_url"].iloc[i], width=120)

                    with col2:
                        st.write(f'**Performance Gradient**')
                        value = df_[string_].iloc[i]
                        value2 = f'{value:+.2f}'
                        if value >= 0.5:
                            c_text_bold("green",value2)
                        elif value <= -0.5:
                            c_text_bold("red",value2)
                        else:
                            c_text_bold("orange",value2)
                        #st.write(f'{df_[string_].iloc[i]:+.2f}')
                        # st.metric(
                        #     label="**Performance Gradient**",
                        #     value=f'{df_[string_].iloc[i]:+.2f}'
                        # )

                    with col3:
                        st.write(f'**Win Rate**')
                        st.write(f'{df_["win_rate"].iloc[i]:.2f}%')

        # col_1, col_2, col_3 = st.columns([10,0.5,10])

        # with col_1:
        #     st.subheader("Performance Gradient")
        #     performance_grad_card("gradient",df_trends)
        # with col_3:
        #     st.subheader("Discriminated Performance Gradient")
        #     performance_grad_card("gradient_discriminated",df_trends_d)

        col_1, col_2, col_3 = st.columns([10,0.5,10])
        with col_1:
            st.subheader("High-Rank Specialists")
            performance_grad_card("gradient",df_trends_HRS)
        with col_3:
            st.subheader("High-Rank Specialists (Discriminated)")
            performance_grad_card("gradient_discriminated",df_trends_d_HRS)

        col_1, col_2, col_3 = st.columns([10,0.5,10])
        with col_1:
            st.subheader("Rank Consistent")
            performance_grad_card("gradient",df_trends_RC)
        with col_3:
            st.subheader("Rank Consistent (Discriminated)")
            performance_grad_card("gradient_discriminated",df_trends_d_RC)

        col_1, col_2, col_3 = st.columns([10,0.5,10])
        with col_1:
            st.subheader("Low-Rank Specialists")
            performance_grad_card("gradient",df_trends_LRS)
        with col_3:
            st.subheader("Low-Rank Specialists (Discriminated)")
            performance_grad_card("gradient_discriminated",df_trends_d_LRS)

        #for loop that iterates through all top_heroes_id

    def trending_expander():
        st.title("Tooltip")
        with st.expander("Top Hero Performance"):
            st.markdown("Top 5 heroes(according to winrate) shown per rank")
        with st.expander("Performance By Rank"):
            st.markdown("Tracking winrate across ranks for each hero shown")
        with st.expander("Performance Gradient"):
            st.markdown("Gradient of best fit line drawn across Performane By Rank graph")
            st.markdown("Indicates potential winrate increase as rank tier increases(High skill cap)")
            st.markdown("Positive Performance Gradient indicates heroes having more impact at higher ranks")
            st.markdown("Negative Performance Gradient indicates heroes having less impact at higher ranks")
        with st.expander("Discriminated Performance Gradient"):
            st.markdown("Gradient of best fit line drawn across Performane By Rank graph(Rank tier 4-7)")

    @st.fragment
    def trending_heroes_display():

        st.title("Top Hero Performance")

        st.divider()

        df_filtered = filter_main(0,1,0)

        display_trendings(df_filtered)

        st.divider()

        trending_expander()

    trending_heroes_display()

if st.session_state.page == "Hero Statistics":

    @st.fragment
    def hero_statistics_display():

        st.title("Weekly Ranked Statistics")

        st.divider()

        df_filtered = filter_main()

        #st.divider()

        #df_filtered = df[df["timestamp"] == st.session_state.timestamp]

        st.dataframe(
            df_filtered.drop(columns=["hero_id","timestamp"]),
            column_order=[
            "Rank",
            "localized_name",
            "appearances",
            "appearance_rate",
            "wins",
            "win_rate"
            ],
            use_container_width=True,
            hide_index=True,
            height="content",
            column_config={
                "Rank": st.column_config.TextColumn("Rank"),
                "localized_name": st.column_config.TextColumn("Hero"),
                "appearances": st.column_config.NumberColumn("Appearance"),
                "appearance_rate": st.column_config.NumberColumn("Appearance rate",
                    format="%.2f%%"),
                "wins": st.column_config.NumberColumn("Wins"),
                "win_rate": st.column_config.NumberColumn(
                    "Win Rate (%)",
                    format="%.2f%%"
                )
            }
        )

    hero_statistics_display()
    
################### CLUSTER CODE
elif st.session_state.page == "Cluster Diagram":
    
    @st.fragment
    def cluster_diagram_display():

        df_filtered = filter_main()

        st.divider()

        fig = px.scatter(
            df_filtered,
            x="appearance_rate",
            y="win_rate",
            hover_name="localized_name",
            title="Hero Pick Rate vs Win Rate",
            labels={
                "appearance_rate": "Appearance Rate (%)",
                "win_rate": "Win Rate (%)",
                "matches_played": "Matches Played"
            }
        )
        st.plotly_chart(fig, use_container_width=True)
    #cluster_diagram_display()



    def cluster_select():
        col1,col2 = st.columns(2)

        with col2:
            selection_ = st.selectbox(
                "Cluster Type",
                options=["None","kmeans_cluster", "dbscan_cluster"]
            )

        st.session_state.cluster_type = selection_

    def standard_scaler(df_):

        features = [
            "appearances",
            "appearance_rate",
            "win_rate"
        ]

        df_cluster = df_.dropna(subset=features).copy()

        scaler = StandardScaler()
        df_scaled = scaler.fit_transform(df_cluster[features])

        return df_scaled, df_cluster, features

    def cluster_kmeans(df_,df_cluster_,features_,fig_,show_cluster_):
        
        
        #Calculating k-means cluster
        kmeans = KMeans(
            n_clusters=3,
            random_state=42,
            n_init=10
        )

        df_cluster_["kmeans_cluster"] = kmeans.fit_predict(df_)

        summary_kmeans = df_cluster_.groupby("kmeans_cluster")[features_].mean().round(3)

        #st.code(summary_kmeans)

        #Calculating DBSCAN
        dbscan = DBSCAN(
            eps=0.8,
            min_samples=5
        )

        df_cluster_["dbscan_cluster"] = dbscan.fit_predict(df_)

        summary_dbscan = df_cluster_.groupby("dbscan_cluster")[features_].mean().round(3)

        cluster_colors = {
            0: "#2ECC71",
            1: "#3498DB",
            2: "#E74C3C",
            3: "#D2D818"
        }

        if "cluster_colors" not in st.session_state:
            st.session_state.cluster_colors = {
                0: "#2ECC71",
                1: "#3498DB",
                2: "#E74C3C",
                3: "#D2D818"
            }

        st.session_state.cluster_color_0 = "#2ECC71"

        #st.code(c_text_bold("#2ECC71","Somethign"))

        for cluster in sorted(df_cluster_["kmeans_cluster"].unique()):
            cluster_df = df_cluster_[
                df_cluster_["kmeans_cluster"] == cluster
            ]

            fig_.add_trace(go.Scatter(
                x=cluster_df["appearance_rate"],
                y=cluster_df["win_rate"],
                mode="markers",
                name=f"Cluster {cluster}",
                
                marker=dict(
                    size=22 if show_cluster_ else 0,
                    color="rgba(0,0,0,0)",
                    symbol="circle",
                    line=dict(
                        color=cluster_colors[cluster],
                        width=3 if show_cluster_ else 0
                    )
                ),

                text=cluster_df["localized_name"],
                hovertemplate=(
                    "<b>%{text}</b><br>" +
                    "Pick Rate: %{x:.2f}%<br>" +
                    "Win Rate: %{y:.2f}%<br>" +
                    "<extra></extra>"
                )
            ))

        return summary_kmeans
    
    def cluster_dbscan(df_,df_cluster_,features_,fig_):
        dbscan = DBSCAN(
            eps=0.8,
            min_samples=5
        )

        df_cluster_["dbscan_cluster"] = dbscan.fit_predict(df_)
        summary = df_cluster_.groupby("dbscan_cluster")[features_].mean().round(3)

        return summary

    @st.cache_data(ttl=600)
    def cluster_diagram_display_(df_plot,show_clusters_):

        size_scale=0.65

        # Chart dimensions
        chart_width = 1000
        chart_height = 650

        # Axis ranges with padding
        x_min = df_plot["appearance_rate"].min()
        x_max = df_plot["appearance_rate"].max()
        y_min = df_plot["win_rate"].min()
        y_max = df_plot["win_rate"].max()

        x_range = max(x_max - x_min, 1) * 1.15
        y_range = max(y_max - y_min, 1) * 1.15

        x_center = (x_min + x_max) / 2
        y_center = (y_min + y_max) / 2

        x_axis_range = [x_center - x_range/2, x_center + x_range/2]
        y_axis_range = [y_center - y_range/2, y_center + y_range/2]

        # Plot dimensions after margins
        plot_width = chart_width - 100
        plot_height = chart_height - 130

        # Icon size in pixels
        icon_px = 38

        # Convert pixel dimensions into chart coordinates
        icon_width = icon_px * (
            x_axis_range[1] - x_axis_range[0]
        ) / plot_width

        icon_height = icon_px * (
            y_axis_range[1] - y_axis_range[0]
        ) / plot_height

        fig = go.Figure()

        # Add hero icons
        for _, row in df_plot.iterrows():

            fig.add_layout_image(
                dict(
                    source=row["icon_url"],
                    x=row["appearance_rate"],
                    y=row["win_rate"],
                    xref="x",
                    yref="y",
                    xanchor="center",
                    yanchor="middle",
                    sizex=icon_width*size_scale,
                    sizey=icon_height*size_scale,
                    sizing="contain",
                    layer="above"
                )
            )

        # Add invisible scatter points for hover information
        fig.add_trace(
            go.Scatter(
                x=df_plot["appearance_rate"],
                y=df_plot["win_rate"],
                mode="markers",
                marker=dict(
                    size=icon_px*size_scale,
                    opacity=0.01
                ),
                text=df_plot["localized_name"],
                customdata=df_plot[["icon_url"]],
                hovertemplate=
                    "<b>%{text}</b><br>" +
                    "Pick Rate: %{x:.2f}%<br>" +
                    "Win Rate: %{y:.2f}%<br>" +
                    "<extra></extra>"
            )
        )

        
        df_scaled, df_cluster, features = standard_scaler(df_plot)
        df_kmean_summary = cluster_kmeans(df_scaled,df_cluster,features,fig,show_clusters_)
        #df_dbscan_summary = cluster_dbscan(df_scaled,df_cluster,features,fig)

        #st.code(df_kmean_summary)
        #st.code(df_dbscan_summary)

        fig.update_layout(
            title="Dota 2 Hero Pick Rate vs Win Rate",
            width=chart_width,
            height=chart_height,
            xaxis=dict(
                title="Appearance Rate (%)",
                range=x_axis_range
            ),
            yaxis=dict(
                title="Win Rate (%)",
                range=y_axis_range
            ),
            template="plotly_dark",
            hovermode="closest"
        )
        with st.container(border=True):
            st.plotly_chart(fig, use_container_width=True)

        return df_kmean_summary
    


    def cluster_analysis(df_summary):

        clusters = df_summary.shape[0]

        #st.code(df_summary)

        #Create empty cluster tags
        cluster_tags = []

        for i in range(clusters):
            cluster_tags.append([])

        #Assign cluster tags
        for i in range(clusters):
            #Check for highest appearance_rate
            pop_idx = df_summary["appearance_rate"].idxmax()
            if i == pop_idx:
                cluster_tags[i].append(("+ Most Popular","green"))

            #Check for lowest appearance_rate
            least_pop_idx = df_summary["appearance_rate"].idxmin()
            if i == least_pop_idx:
                cluster_tags[i].append(("- Least Popular","red"))

            #Check for highest win_rate
            highest_wr_idx = df_summary["win_rate"].idxmax()
            if i == highest_wr_idx:
                cluster_tags[i].append(("+ Highest Winrate","green"))

            #Check for lowest win_rate
            lowest_wr_idx = df_summary["win_rate"].idxmin()
            if i == lowest_wr_idx:
                cluster_tags[i].append(("- Lowest Winrate","red"))

            cluster_wr = df_summary.loc[i, "win_rate"]  
            if cluster_wr > 50.0:
                cluster_tags[i].append(("+ Positive Winrate","green"))
            if cluster_wr < 50.0:
                cluster_tags[i].append(("- Negative Winrate","red"))

        #st.code(cluster_tags)


        def display_all_tags(i_):
            for i in cluster_tags[i_]:
                st.badge(i[0],color=i[1])

        #Display cluster tags

        cluster_list = df_summary.index.tolist()

        
        
        with st.container(border=True):

            cols = st.columns(clusters, gap="large")

            for i, col in enumerate(cols):
                with col:
                    #cluster_colors = st.session_state.cluster_colors
                    if i == 0:
                        highest_cluster = df_summary["appearance_rate"].idxmax()
                        #st.code(cluster_colors[i])
                        st.metric(
                            label=f"Cluster {highest_cluster}",
                            value=f"**Meta**"
                            # value=f"c_text("red","hi")"
                        )
                        display_all_tags(highest_cluster)
                        cluster_list.remove(highest_cluster)

                    elif i == 1:
                        lowest_cluster = df_summary["appearance_rate"].idxmin()

                        st.metric(
                            label=f"Cluster {lowest_cluster}",
                            value=f"**Unpopular**"
                        )
                        display_all_tags(lowest_cluster)
                        cluster_list.remove(lowest_cluster)

                    else:
                        cluster_no = cluster_list.pop()

                        st.metric(
                            label=f"Cluster {cluster_no}",
                            value=f"**Niche**"
                        )
                        display_all_tags(cluster_no)
    
    @st.fragment
    def cluster_start():
        show_clusters = st.toggle(
        "Show Cluster",
        value=True
        )
        df_kmean_summary = cluster_diagram_display_(df_plot,show_clusters)

        cluster_analysis(df_kmean_summary)

        return df_kmean_summary

    def cluster_expander():
        with st.expander("Clusters"):
            st.markdown("All heroes are seperated into 3 clusters using K-Means algorithm based on win rate and appearance rate")
            st.markdown("***Meta*** Cluster is identified as the heroes with the highest appearance rate")
            st.markdown("***Unpopular*** Cluster is identified as the heroes with the lowest appearance rate")
            st.markdown("***Niche*** Cluster is where the remaining heroes reside")
    st.title("Weekly Ranked Cluster")

    st.divider()

    df_plot = filter_main()

    st.divider()

    df_kmean_summary = cluster_start()

    cluster_expander()
    
    # df_scaled, df_cluster, features = standard_scaler(df_plot)
    # cluster_kmeans(df_scaled,df_cluster,features)

elif st.session_state.page == "Data Overview":
    st.title("Data Overview")

elif st.session_state.page == "Pipeline Monitoring":
    st.title("Pipeline Monitoring")


# %%
