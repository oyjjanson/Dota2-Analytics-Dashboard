# %%
import psycopg2
import os

import sqlalchemy
from sqlalchemy import create_engine, text

from dotenv import load_dotenv
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

def main_reset():
    engine = create_engine(
        f"{DATABASE_URL}"
    )

    print(sqlalchemy.__version__)
    print(psycopg2.__version__)

    with engine.begin() as conn:
        # 1. Delete all existing rows
        conn.execute(text("TRUNCATE TABLE hero_stats"))
# %%