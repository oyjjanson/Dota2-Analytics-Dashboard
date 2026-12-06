
import requests
import random
import config
from dotenv import load_dotenv

import pandas as pd
import pandera.pandas as pa

from collections import Counter

import psycopg2

import sqlalchemy
from sqlalchemy import create_engine, text

import os

#Request for X games for last day
START_TIME = config.START_TIME_ #Replace start time with date you would like to start!!!
END_TIME = config.END_TIME_ #Add*7 to account for an entire weeks worth of data
TIME_STEP = config.TIME_STEP_
MAX_RETRIES = config.MAX_RETRIES_
ALL_MATCH = []
TIME_OUT = config.TIME_OUT_
LOBBY_TYPE_ = config._LOBBY_TYPE_
GAME_MODE_ = config._GAME_MODE_

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

def get_response(url):
    response = requests.get(url,timeout=TIME_OUT)
    if response.status_code == 200:
        match_data = response.json()
        return match_data
    else:
        print("Response failed")
        print(response.status_code)
        
def get_weekly_with_retry(retries,last_stop):
    temp_last_stop = last_stop
    try:
        
        for i in range(temp_last_stop,START_TIME,TIME_STEP):
            
            #INTENTIONAL ERROR
            #num = random.randint(1, 10)
            #if num > 10:
                #raise ValueError("INTENTIONAL ERROR TRIGGERED")
            print("Obtaining matches...")
            base_url = f"https://api.opendota.com/api/explorer?sql=SELECT * FROM public_matches WHERE START_TIME >= {i} AND START_TIME < {i+TIME_STEP} AND {LOBBY_TYPE_} = lobby_type AND {GAME_MODE_} = game_mode"
            temp_match = get_response(base_url)['rows']
            print("Matches obtained...")
            
            temp_last_stop = i + TIME_STEP
            ALL_MATCH.extend(temp_match)

            curr_progress = i - END_TIME + TIME_STEP
            total_progress = START_TIME - END_TIME
            print(f"{curr_progress/total_progress*100}% completed...")
            
            print(f"Batch of {len(ALL_MATCH)} collected...")

        print(f"No. of matches extracted: {len(ALL_MATCH)}")
        return ALL_MATCH
    except Exception as e:
        print(f"Attempt failed: {e}")
        if retries > 0:
            print(f"Attemptng retry... ({retries-1})TRIES REMAINING")
            return get_weekly_with_retry(retries-1,temp_last_stop)

        else:
            raise Exception("Request failed after all retries")
        

#Data cleaning



def is_valid_integer(x):
    return isinstance(x, int) and not isinstance(x, bool)

def is_valid_float(x):
    return isinstance(x, float)

def is_valid_list(x):
    return isinstance(x, list)

def df_clean(matches):
    
    df = pd.DataFrame(matches)
    print(df.head(5))
    #df_copy = df.copy()
    df_len_original = len(df)
    print(f"length of original: {df_len_original}")

    dropped_rows = df[df.isna().any(axis=1)].copy()
    df = df.dropna().reset_index(drop=True)
    print(f"No. of NaN rows dropped: {len(dropped_rows)}")
    print(f"No. of rows retained: {len(df)}")

    print("=====Invalid data=====")
    valid_match_id = df["match_id"].apply(is_valid_integer)
    print(f"No. invalid match_id: {(~valid_match_id).sum()}")

    valid_radiant_win = df["radiant_win"].isin([True, False])
    print(f"No. invalid radiant_win: {(~valid_radiant_win).sum()}")

    valid_start_time_1 = df["start_time"].apply(is_valid_integer)
    valid_start_time_2 = (
        pd.to_numeric(df["start_time"], errors="coerce").between(
            END_TIME,
            START_TIME
        )
    )
    print(f"No. start_time_1: {(~valid_start_time_1).sum()}")
    print(f"No. start_time_2: {(~valid_start_time_2).sum()}")

    valid_duration_1 = df["duration"].apply(is_valid_integer)
    valid_duration_2 = df["duration"].apply(lambda x: x > 0)
    print(f"No. duration_1: {(~valid_duration_1).sum()}")
    print(f"No. duration_2: {(~valid_duration_2).sum()}")

    valid_game_mode_1 = df["game_mode"].apply(is_valid_integer)
    valid_game_mode_2 = df["game_mode"].apply(lambda x: x == 22)
    print(f"No. game_mode_1: {(~valid_game_mode_1).sum()}")
    print(f"No. game_mode_2: {(~valid_game_mode_2).sum()}")

    valid_radiant_team_1 = df["radiant_team"].apply(is_valid_list)
    valid_radiant_team_2 = df["radiant_team"].apply(lambda x: len(x) == 5)
    print(f"No. radiant_team_1: {(~valid_radiant_team_1).sum()}")
    print(f"No. radiant_team_2: {(~valid_radiant_team_2).sum()}")

    valid_dire_team_1 = df["dire_team"].apply(is_valid_list)
    valid_dire_team_2 = df["dire_team"].apply(lambda x: len(x) == 5)
    print(f"No. dire_team_1: {(~valid_dire_team_1).sum()}")
    print(f"No. dire_team_2: {(~valid_dire_team_2).sum()}")

    valid_avg_rank_tier_1 = df["avg_rank_tier"].apply(is_valid_float or is_valid_integer)
    valid_avg_rank_tier_2 = df["avg_rank_tier"].apply(lambda x: x < 90)
    print(f"No. avg_rank_tier_1: {(~valid_avg_rank_tier_1).sum()}")
    print(f"No. avg_rank_tier_2: {(~valid_avg_rank_tier_2).sum()}")

    valid_records = (
        valid_match_id
        & valid_radiant_win
        
        & valid_start_time_1
        & valid_start_time_2

        & valid_duration_1
        & valid_duration_2

        & valid_game_mode_1
        & valid_game_mode_2

        &valid_radiant_team_1
        &valid_radiant_team_2

        &valid_dire_team_1
        &valid_dire_team_2

        &valid_avg_rank_tier_1
        &valid_avg_rank_tier_2
    ) 

    df_invalid = df[~valid_records].copy()
    df_clean = df[valid_records].copy()
    print("=====END OF INVALID DATA=====")
    print("Original records:", len(df))
    print("Valid records:", len(df_clean))
    print("Invalid records:", len(df_invalid))

    print(df_invalid)

    return df, df_clean, df_invalid

def df_validate(dataframe,dataframe_clean):
    schema = pa.DataFrameSchema(
        columns={
            "match_id": pa.Column(int,nullable=False),
            "match_seq_num": pa.Column(int,nullable=False),
            "radiant_win": pa.Column(bool,nullable=False),
            "start_time": pa.Column(int,nullable=False),
            "duration": pa.Column(int,checks=pa.Check.gt(0)), #checks=pa.Check.gt(0) # Every value must be greater than 0
            "game_mode": pa.Column(int,checks=pa.Check.eq(22)),
            "avg_rank_tier": pa.Column(float,checks=pa.Check.in_range(min_value=0,max_value=90,include_min=False,include_max=False),coerce=True),
            "radiant_team": pa.Column(list,checks=pa.Check(lambda x: x.apply(len) == 5)),
            "dire_team": pa.Column(list,checks=pa.Check(lambda x: x.apply(len) == 5))
        },
        drop_invalid_rows=True
    )

    # Execute the validation against our DataFrame (df)
    # Checks whether df follows all the rules defined in schema
    # If validation passes, returns the validated DataFrame
    # If validation fails, raises an exception
    validated_df = schema.validate(dataframe,lazy=True)

    # Display the validated DataFrame
    print(f"Unvalidated data {len(dataframe)}")
    print(f"Validated data {len(validated_df)}")
    print(f"Data cleaned == validated: {dataframe_clean.equals(validated_df)}")

import pandas as pd
from collections import Counter, defaultdict

def win_rate_count(df):
    #TRANSFORMATION


    # 1. Count hero appearances across both teams
    tier_hero_counts = defaultdict(Counter)
    tier_win_counts = defaultdict(Counter)

    for avg_rank_tier, radiant_team, dire_team, radiant_win in df[
        ["avg_rank_tier", "radiant_team", "dire_team", "radiant_win"]
    ].itertuples(index=False, name=None):

        tier = avg_rank_tier//10
        
        # Count all appearances
        tier_hero_counts[tier].update(radiant_team)
        tier_hero_counts[tier].update(dire_team)
        
        #hero_counts.update(radiant_team)
        #hero_counts.update(dire_team)

        # Count winning heroes
        if radiant_win:
            tier_win_counts[tier].update(radiant_team)
        else:
            tier_win_counts[tier].update(dire_team)


    # Generate hero statistics
    hero_data = []
    print(len(tier_hero_counts))
    for tier in range(len(tier_hero_counts)+1):

        appearances = tier_hero_counts[tier]
        wins = tier_win_counts[tier]

        total_tier_appearances = sum(appearances.values())

        for hero_id, appearances in appearances.items():

            hero_wins = wins.get(hero_id, 0)

            hero_data.append({
                "hero_id": hero_id,
                "rank_tier": tier,
                "appearances": appearances,
                "appearance_rate": (appearances / total_tier_appearances) * 100 * 10,
                "wins": hero_wins,
                "win_rate": (hero_wins / appearances) * 100
            })

    # Create DataFrame
    hero_stats = pd.DataFrame(hero_data)

    # Sort results
    hero_stats = hero_stats.sort_values(
        by=["win_rate", "appearance_rate"],
        ascending=[False, False]
    ).reset_index(drop=True)

    print(hero_stats.head(50))
    print(hero_stats["appearance_rate"].sum())
    print(len(hero_stats))

    return hero_stats

def insert_hero_info(df):
    base_url = f"https://api.opendota.com/api/constants/heroes"
    hero_constant = get_response(base_url)
    df_heroes = pd.DataFrame(hero_constant).transpose()
    print(df_heroes)
    print(len(df_heroes))
    df["localized_name"] = df["hero_id"].map(df_heroes.set_index("id")["localized_name"])
    df["timestamp"] = START_TIME
    return df
    print(df.head(20))

def load_dataframe(df):
    
    engine = create_engine(
        f"{DATABASE_URL}"
    )

    print(sqlalchemy.__version__)
    print(psycopg2.__version__)
    with engine.connect() as conn:
        result = conn.execute(text("SELECT version();"))
        print(result.fetchone())

    df.to_sql("hero_stats",engine,if_exists="append",index=False)

    with engine.connect() as conn:
        count = conn.execute(text("SELECT COUNT(*) FROM hero_stats;")).scalar()
        print("Rows now in Postgres:", count)

        sample = conn.execute(text("SELECT * FROM hero_stats LIMIT 5;")).fetchall()
        print("Sample data:", sample)