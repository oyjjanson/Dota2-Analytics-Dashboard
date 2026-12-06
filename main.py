# %%
import config
from ETL import get_weekly_with_retry
from ETL import df_clean
from ETL import df_validate

from ETL import win_rate_count
from ETL import insert_hero_info

from ETL import load_dataframe

ALL_MATCH = []
MAX_RETRIES = config.MAX_RETRIES_
END_TIME = config.END_TIME_

def transform(df):
    hero_stats = win_rate_count(df)
    df_final = insert_hero_info(hero_stats)
    return df_final

def extract():
    ALL_MATCH = get_weekly_with_retry(MAX_RETRIES,END_TIME)
    print(f"{len(ALL_MATCH)} matches into df_clean")
    df,df_cleaned,df_invalid = df_clean(ALL_MATCH)
    df_validate(df,df_cleaned)
    return df_cleaned

def load(df):
    load_dataframe(df)

def main():
    df_cleaned = extract()
    df_final = transform(df_cleaned)
    load(df_final)
    
if __name__ == "__main__":
    main()
    
# %%
