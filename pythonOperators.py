# %%
import os
import config
from pathlib import Path

import time

from datetime import datetime, timedelta, timezone

import pandas as pd

from dotenv import load_dotenv
load_dotenv()

import config
import requests
DATABASE_URL = os.getenv("DATABASE_URL")

import psycopg2
import sqlalchemy
from sqlalchemy import create_engine, text

current_dir = Path(__file__).resolve().parent

config_path = current_dir / "config.py"

#from IPython.display import display, Image
# %%
#print(config_path)

#Updates START_TIME to one week in future
def update_timestamp(_time):
    with open(f"{config_path}", "r") as file:
        content = file.read()
    print(f"db max START_TIME: {_time}")
    search = config.START_TIME_
    print(f"config.py START_TIME: {search}")
    replace = _time
    print(f"replacement START_TIME: {replace}")
    print(f"replacing {search} with: {replace}")

    content = content.replace(f"START_TIME_ = {search}", f"START_TIME_ = {replace}")

    with open(f"{config_path}", "w") as file:
        file.write(content)

    print("Config file:")
    print(content)

def from_db_update_config():
    lastest_timestamp = -1
    engine = create_engine(DATABASE_URL)

    # Read data from Neon
    with engine.connect() as conn:

        print("Connected user:",
            conn.execute(text("SELECT current_user")).scalar())

        df = pd.read_sql(
            text("SELECT * FROM hero_stats"),
            conn
        )

        print("\nRetrieved data:")
        print(df.head())

        print("\nNumber of rows retrieved:", len(df))

        list_of_timestamps = df["timestamp"].unique().tolist()

        print(list_of_timestamps)

        lastest_timestamp = int(df["timestamp"].max())

        print(f"Latest timestamp: {lastest_timestamp}")

        curr_time = int(time.time())

        if curr_time > (lastest_timestamp + config.OFFSET):
            print(f"Full week ahead of latest database latest time")
            update_timestamp(lastest_timestamp + config.OFFSET)
        else:
            time_left = (lastest_timestamp + config.OFFSET) - curr_time
            raise ValueError(f"Needs {time_left}")

    #except Exception as e:
        #print("Database connection failed:", e)
# %%
def get_UNIX_sunday(weeks_back):
    today = datetime.now(timezone.utc).date()

    last_sunday = today - timedelta(
        days=(today.weekday() + 1) % 7
    )

    sundays = []

    for i in range(weeks_back):
        sunday = last_sunday - timedelta(weeks=i)

        timestamp = int(
            datetime.combine(
                sunday,
                datetime.min.time(),
                tzinfo=timezone.utc
            ).timestamp()
        )

        sundays.append(timestamp)
    
    print(sorted(sundays))
    update_timestamp(sorted(sundays)[0])
#get_UNIX_sunday(4)
# %%
#Checks if atleast a week has passed compared to START_TIME config file
def one_week_check():
    current_timestamp = int(time.time()) + 24*60*60 #Add 1 day buffer incase of slow uploads to API
    if current_timestamp >= config.START_TIME_:
        print(current_timestamp)
    else:
        time_left = current_timestamp - config.START_TIME_
        raise ValueError(f"Needs {time_left}")

# %%
def from_db_delete_last_timestamp():
    lastest_timestamp = -1
    engine = create_engine(DATABASE_URL)

    # Read data from Neon
    with engine.connect() as conn:

        print("Connected user:",
            conn.execute(text("SELECT current_user")).scalar())

        df = pd.read_sql(
            text("SELECT * FROM hero_stats"),
            conn
        )

        print("\nNumber of rows retrieved:", len(df))

        list_of_timestamps = df["timestamp"].unique().tolist()

        print(list_of_timestamps)

        lastest_timestamp = int(df["timestamp"].max())

        result = conn.execute(
            text("""
                DELETE FROM hero_stats
                WHERE CAST(timestamp AS BIGINT) = :ts
            """),
            {"ts": lastest_timestamp}
        )

        conn.commit()

        print(f"Deleted {lastest_timestamp}")

        print(f"Deleted {result.rowcount} rows")

        df = pd.read_sql(
            text("SELECT * FROM hero_stats"),
            conn
        )

        print("\nNumber of rows retrieved:", len(df))

        conn.close()

#print(get_UNIX_sunday(4))
#from_db_delete_last_timestamp()


# %%
def load_dataframe_hero_info(df):
    
    engine = create_engine(
        f"{DATABASE_URL}"
    )

    print(sqlalchemy.__version__)
    print(psycopg2.__version__)
    with engine.connect() as conn:
        result = conn.execute(text("SELECT version();"))
        print(result.fetchone())

    with engine.begin() as conn:
        conn.execute(text("TRUNCATE TABLE hero_info"))

    df.to_sql("hero_info",engine,if_exists="append",index=False)

    with engine.connect() as conn:
        count = conn.execute(text("SELECT COUNT(*) FROM hero_info;")).scalar()
        print("Rows now in Postgres:", count)

        sample = conn.execute(text("SELECT * FROM hero_info LIMIT 5;")).fetchall()
        print("Sample data:", sample)

def load_hero_info():

    url = f"https://api.opendota.com/api/constants/heroes"

    response = requests.get(url, timeout=10)
    response.raise_for_status()

    df = pd.DataFrame(response.json())

    df = df.transpose()

    #print(df.head(5))
    #print(df)
    #print(df.columns.tolist())
    #print(df.head(5).to_dict("records"))
    

    # # # Build full icon URL
    df["icon_url"] = (
        "https://cdn.cloudflare.steamstatic.com" + df["icon"]
    )
    df["img_url"] = (
        "https://cdn.cloudflare.steamstatic.com" + df["img"]
    )

    load_dataframe_hero_info(df)

    #url = df.iloc[0]["img_url"]
    #print(df.head(1))

    # Select Anti-Mage
    #hero = df[df["id"] == 1].iloc[0]

    #print("Hero:", hero["localized_name"])
    #print("URL:", hero["icon_url"])

    # # Check URL availability
    # image_response = requests.get(hero["icon_url"], timeout=10)
    # print("HTTP Status:", image_response.status_code)

    # Display image directly in VS Code
    # display(Image(data=image_response.content))

    #response = requests.get(url, timeout=10)
    #response.raise_for_status()

    #display(Image(data=response.content))

#load_hero_info()
# %%
