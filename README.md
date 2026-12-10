# Dota2-Analytics-Dashboard
Data engineering project of an end-to-end pipleline from OpenDota API to a Streamlit dashboard
- Developed an automated ETL pipeline integrating OpenDota API data using Python and Pandas
- Implemented data validation, error handling and automated database updates
- Integrated PostgreSQL (Neon) with Streamlit to deliver interactive analytical dashboards
- Implemented Apache Airflow DAGs to orchestrate scheduled data extraction, transformation and database updates
- Containerised workflow orchestration using Docker

# System Architecture Diagram

<img width="776" height="483" alt="System Architecure2" src="https://github.com/user-attachments/assets/60e5db44-381c-4dbb-9428-3a20b78bb4b2" />

# Technology Used
Python/Pandas

PostgreSQL/Neon

Apache airflow

Docker

Streamlit

# Table of Contents
* [Project Objective](#project-objective)
* [Existing Platforms](#existing-platforms)
  * [Dotabuff](#1-dotabuff)
  * [STRATZ](#2-stratz)
  * [Conclusion](#conclusion) 
* [Data Source and Requirements](#data-source-and-requirements)
  * [Data Requirements](#data-requirements)
  * [Data Endpoints](#data-endpoints)
  * [Data Evaluation](#data-evaluation)
* [Data Architecture](#data-architecture)
  * [Bronze Layer -  Ingestion](#bronze-layer)
  * [Silver Layer - Cleaning and Validation](#silver-layer)
  * [Gold Layer - Modelling and Aggregation](#gold-layer)
* [Dashboard and Analytics](#dashboard-and-analytics)
  * [Landing Page](#landing-page)
  * [Cluster Diagram Page](#cluster-diagram-page)
  * [Hero Statistics Page](#hero-statistics-page)
* [Orchestrating and Automating Pipeline](#Orchestrating-and-automating-pipeline)
  * [Historical Ingest](#historical-ingest)
  * [Weekly Ingest](#weekly-ingest)
  * [Clear Database](#clear-database)

# Project Objective
Dota 2 Weekly is aimed at building an exploratory analytics platform that investigates hero popularity, performance and behavioural patterns across different skill brackets using statistical analysis and machine learning.
This was done to fill a niche as most Dota2 analytics sites do not contain tools to investigate relationships across heroes based on performance and how each hero fit into the current meta.

Rather than simply presenting existing statistics, the objective is to transform aggregated match data into meaningful analytical insights that help identify hero performance and patterns characteristics across different skill levels along with appropriate visuals.

# Existing platforms

  ## 1. Dotabuff: 
  
Focused on player statistics, match history and hero statistics. 

<img width="1215" height="717" alt="dotabuff_playerpage" src="https://github.com/user-attachments/assets/adbae559-0ebe-4db6-be44-c0538496ff05" />

This allows players to explore hero performance, match history and player statistics.

Most of the displayed statistics are populated tables with filters that users may use to investigate based on their curiosity.

Exploring relationships using Dotabuff is mostly player driven.

  ## 2. STRATZ: 
  
Focuses on individual matches through analytics per match, performance modelling of player and minute by minute statistics.

<img width="1221" height="908" alt="stratz_playerpage" src="https://github.com/user-attachments/assets/690bc9cb-4576-4b6d-bdf7-196e7944bc50" />

Similar to Dotabuff, features includes player statistics, match hero and hero statistics. Mostly focused on the individual player rather than the game as a whole. 

Lacks analysis on how the entire player base performs.

 ## Conclusion

Mentioned platforms provide extensive Dota 2 statistics and analytical tools mostly for a single player but lack visualisations for how the spectrum of players perform. However, this project implements custom analytical methodology, such as performance gradients and hero clustering to investigate hero performance and trends across the player base.

# Data Source and Requirements

Project uses OpenDota API as its data source. It is a REST-based API that provides Dota2 match data, player statistics and hero analytics. It is able to provide raw match-level statistical data that can be used to build the analytical features we want. The OpenDota API has a free tier and a paid tier, the free tier's mean feature is that it has a call limit of 3000 calls/day and 60 calls/min. This will be sufficient for our use case as it has features that allows us to use 1 call for a batch of 500,000+ matches to be aggregated making it extremely call-efficient.

<img width="906" height="689" alt="opendota_ingestion" src="https://github.com/user-attachments/assets/6df6cab7-62ce-41af-b90a-317b180fbe7b" />

Other viable data source options include: STRATZ API and Steam Web API. 

## Data Requirements

Given our previous conclusion on our use case, output data must be able to support:
 1. Hero performance analysis across different skill brackets
 2. Filtering by rank - Allows user/owner to filter/analyse hero statistics by rank
 3. Filtering by week - Allows user/owner to filter/analyse hero statistics by week
 4. Weekly ingestion to have a summary of the meta during the past week
 5. Comprehensive enough to represent the weekly performance of all heroes throughout all ranks, everyday

Ideal dataset should contain the following:
 1. Match ID - Unique identification of each match and duplicate prevention
 2. Match timestamp - Historical analysis
 3. Game mode - Filtering for a "ranked" game mode
 4. Average Rank Tier - Grouping games by rank
 5. Heroes ID - Identifying heroes used in matches
 6. Match Outcome - Identifying win/losses

With these fields, aggregated data will be sufficiently historical, consistent and structured to support downstream analysis.

This will result in reliable match-level data that can be transformed into hero-level statistics.

## Data Endpoints

OpenDota API provides multiple endpoints that could be used to obtain the data that we desire. Image below showcases the OpenDota API documentation that feature endpoints we may use to fulfil our data requirements.

<img width="1250" height="827" alt="opendota_endpoints" src="https://github.com/user-attachments/assets/a84de666-df93-41c3-81be-c35912cf346e" />

**Endpoint 1: Match ID**
https://api.opendota.com/api/matches/{match_id}

This endpoint retrieves comprehensive data with a match_id. In addition to most of the data that we need, it returns data such as, objective taken, picks and bans, player id, throws, pause time and duration and much more.

For a single call, we are able to obtain comprehensive information on a particular match. The amount of information returned exceeds our use case by a great deal. This endpoint is more suited for comprehensive features that analyses individual matches than the game state as a whole.

**Endpoint 2: Pro Matches**
https://api.opendota.com/api/proMatches

This endpoint retrieves the latest 100 match records with a match_id or specified parameter value below the provided threshold for pro matches. The information provided by this does cover our use case such as, winning side, timestamp, heroes used. However, this endpoint only returns pro matches and is unable to represent how the general player base of Dota 2 performs.

For a single call, we are able to obtain up to a 100 matches that pro players have played which is sufficient for our use case, if we were only analysing pro players and not the whole player base. This endpoint is more suited for pro player/tournament analysis.

**Endpoint 3: Public Matches**
https://api.opendota.com/api/publicMatches

This endpoint retrieves a random sample of 100 match records with a match_id or specified parameter value below the provided threshold, other parameters include a min_rank and max_rank that filters specifically for ranked matches within those numbers. The information provided covers all of our use case such as, winning side, timestamp, heroes used, game mode and rank tier.

For a single call, we are able to obtain 100 randomly sampled matches of public matches. Despite satisfying most of our data requirements, this endpoint supplies incomplete data as we would like to aggregate over a all of the matches played by the player based rather than a random 100. Randomly sampling data of 100 per batch would dontain missing data and a chance of duplicates.

**Endpoint 4: Explorer**
https://api.opendota.com/api/explorer

This endpoint retrieves a large batch of data with the submission of arbitrary SQL queries to the database. SQL query can be used to filter for time stamps - making incremental loading of data easier, game mode - narrowing the search parameters to only ranked games of Dota. The data provided covers all our use case such as, winning side, timestamp, heroes used, game mode and rank tier. The number of ranked matches returned is almost always limited by the timeout duration of the request. Limit seems to be around 500,000 to 800,000 matches.

For a single call, we are able to obtain up to 500,000+ matches of Dota2 that fulfils our use case. This should be ideal for our data needs.

## Data Evaluation

Data quality of ingested data shall be assessed by DAMA's (International organisation for enterprise data management) standard to serve as a baseline. In addition to the mentioned standards, we will add relevance for good measure. Endpoints we mention will be evaluated against them.

   1. Consistency - Data values should not conflict with other values across data sets
   2. Accuracy - The should be no errors in the data (Handled in medallion layer)
   3. Validity - The data should conform to a certain format (Handled in medallion layer)
   4. Completeness - There should be no missing data
   5. Timeliness - The data should be up to date (Handled in orchestration)
   6. Uniqueness - There should be no duplicates (Handled in medallion layer)
   7. Relevance - The data should relate to our use case

| Endpoint | Consistency | Accuracy | Validity | Completeness | Timeliness | Uniqueness | Relevance | Ingest |
| :--------: | :--------: | :--------: | :--------: | :--------: | :--------: | :--------: | :--------: | :--------: |
| Match ID | :white_check_mark: |  |  | :white_check_mark: |  |  | :white_check_mark: | :x: |
| Pro Matches | :white_check_mark: |  |  | :white_check_mark: |  |  | :x: | :x: |
| Public Matches | :white_check_mark: |  |  | :x: |  |  | :white_check_mark: | :x: |
| Explorer | :white_check_mark: |  |  | :white_check_mark: |  |  | :white_check_mark: | :white_check_mark: |

From the table above, the 2 most likely endpoints we may use would be Match ID and Explorer. Match ID contains all of the appropriate fields we want. However, 1 call would only output 1 match which would exceed our call limit easily as number of matches we would be in the hundreds of thousands. The Explorer endpoint is selected as it is able to output a day's worth of filtered matches reliably at the expense of a single call while fulfilling all other standards.

# Data Architecture

Data will be organised using the medallion architecture.

   1. Bronze Layer: This layer will ingest data from the Explorer endpoint as listed in the previous section.
   2. Silver Layer: This layer will function as the transformation layer. Data will be cleaned and validated for use in our  downstream data needs.
   3. Gold Layer: This layer will aggregate hero performance statistics such as appearances/wins and appearance rate/win rate. Data is aggregated across individual rank tiers to support comparative performance analysis across different skill brackets.

The resulting dataset is stored as an analytical table that serves as the primary data source for the Streamlit dashboard's analytics.

Ingesting data will be done using Endpoint #4. We will be ingesting 7 times for each day of the week, every week to obtain data on past week's performance.

Using filters that follows, we will be ingesting approximately 500,000+ records of matches per call for a total of 7 calls.

   1. Within provided timestamp - Ensuring no repeated records
   2. Lobby type is "all pick"
   3. Game mode is "ranked"

## Bronze Layer

This layer will cover ingestion of data from selected endpoint.

An error handling feature has been added to the retrieval function to handle transient errors that are rectified upon retries. A retry logic and check-pointing feature has also been added to the function to create a more robust from of data retrieval. The implemented retry logic and check-pointing ensures smooth handling of transient errors without losing previously retrieved data. Code is as shown below.

```python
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
            print(f"Attempting retry... ({retries-1})TRIES REMAINING")
            return get_weekly_with_retry(retries-1,temp_last_stop)

        else:
            raise Exception("Request failed after all retries")
```

Image below shows the logs of the above code's output.

<img width="1182" height="744" alt="logs_bronze1" src="https://github.com/user-attachments/assets/6b5b1a05-ea46-4c8c-8908-d6b7ed3cec95" />

Logs show the following:
   1. Dealing with transient errors - It reports a transient error at line 16 and automatically retries it at line 18 showing its robustness as it continues without losing progress entirely
   2. Outputs a data frame with 3 million records - Line 39 to line 46 shows a sample of the top few rows

Due to the amount of data obtained, storing the bronze layer on a server is infeasible for our use case as this only accommodates one week of data and we intend to store multiple weeks for analysis.

## Silver Layer

This layer will cover the cleaning and validation of the upstream data according to mentioned checks below.

Function shown below will perform the following:
   1. Drop NaN rows
   2. match_id is valid integer
   3. radiant_win is valid boolean value - Checks if a game has been won by either side, removes record otherwise
   4. start_time is valid between START_TIME and END_TIME - Checks if timestamp on game is within requested time in explorer endpoint
   5. duration is valid integer - Checks if duration of game is more than 0, this prevents games that were ended early due to disconnects, leaves, etc.
   6. radiant_team is valid list and has a length of 5 - Checks if all 5 heroes were selected thus commencing a legitimate game without any bugs that caused uneven games e.g., 4v5
   7. dire_team is valid list and has length of 5 - Same as radiant_win
   8. avg_rank_tier is valid float or valid integer - Checks if game is within rank tiers 0 to 90

```python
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
```

Below shows logs of the code mentioned.

<img width="1205" height="562" alt="logs_silver1" src="https://github.com/user-attachments/assets/5ff1cf1c-7f67-45b1-9e1c-541eb620beff" />

Logs show the following:
   1. Dropped NaN records - Line 50
   2. Invalid data per type - Line 52 to line 66
   3. Invalid data dropped in total - Line 70
   4. Dataframe of dropped records - Line 71 to 78

Data has been cleaned for downstream layer for further processing of data while providing a summary of data that has been marked as invalid and dropped from the cleaned dataframe.

We will continue to refrain from uploading any kind of data from the silver layer as there is still 3 million entries of data that we would not like to store as-is.

## Gold Layer

Data modelling and aggregation happens on this layer for this project. 

Our output data must be sufficient for our use case, this would mean we are unable to aggregate over ranks and weeks too soon as our output data would require to have these fields separate for filtering/comparison. This would require an additional column to identify our data as it is being modelled.

Our set of fields to store our data is as follows:
   1. hero_id - This would be the hero id that has been given to the unique heroes in the game (integer)
   2. rank_tier - Ranking of players according to average matchmaking rating (integer)
   3. appearances - Total appearances of a hero (ingeter)
   4. appearance_rate - Percentage rate of appearance of a hero (float)
   5. wins - Total wins of a hero (integer)
   6. win_rate - Percentage win rate of a hero (float)
   7. localized_name - Name of hero based on id (string)
   8. timestamp - Time of last Saturday at 00:00 of data ingestion (integer)

Code below has been divided into 2 iterations.

   1. First part iterates through upstream data to count total appearances and total wins of all heroes for each rank tier.
   2. Second part iterates through the tiers to calculate each appearance rate and win rate of all heroes for each rank tier.

```python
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
```

Logs shown below are an example of its output:

<img width="1227" height="787" alt="logs_gold1" src="https://github.com/user-attachments/assets/12f18b19-bf9a-44ea-9a49-0bd422b1df91" />

Each record has a unique hero_id, rank_tier and timestamp. Making data retrieval easy for our use case of dash-boarding/analysis.

We have created a Dataframe with our selected fields as mentioned above, readying it to be uploaded into a database. 

Our database follows the OBT design as our analytical workload is aggregation heavy, read-oriented and focused on hero performance across rank tiers and weeks.

# Dashboard and Analytics

The goal of our project is to be able to provide a weekly summary to the user on Dota 2, in-depth analysis and an overview of the game throughout rank tiers and week.

We will achieve this by providing 2 pages for users to navigate. 
   1. Landing Page - This will be a simple dashboard that gives players a overview of the meta in the past week
   2. Cluster diagram Page - This will place all heroes on a cluster diagram of win rate to appearance rate

## Landing Page
<img width="1542" height="808" alt="Trending1" src="https://github.com/user-attachments/assets/79c16fc6-1606-45e1-a070-b5c21627f124" />
<img width="1545" height="870" alt="Trending2" src="https://github.com/user-attachments/assets/c69c0efa-a145-441b-8744-4b403e577e7f" />

Trending page shows top 5 heroes of each rank by win rate. This gives users an overview of the top performing heroes in the past week.

Furthermore, a graph shows all mentioned heroes above how they perform throughout the ranks. This gives players insight as to which heroes have an increase/decrease effectiveness as rank increases. 

Heroes have their performance gradient listed and separated into 3 categories:

  1. High-Rank Specialists: increased effectiveness as rank increases
  
  2. Rank-Consistent: consistent effectiveness as rank increases
  
  3. Low-Rank Specialists: decreased effectiveness as rank increases

As this page already categorises data based on rank, page has week as the only filter.

## Cluster Diagram Page

<img width="1528" height="873" alt="Cluster1" src="https://github.com/user-attachments/assets/306d4c2f-98be-4659-8fa8-df3e8e524cca" />

Cluster diagram page shows how statistics can be presented with 2 dimensions of information readily available.

Heroes' statistics are displayed with win/appearance rates presented relative to each other at a single glance. Outliers become evident and can be investigated by hovering over them to reveal more details about them.

Heroes are group into clusters using K-means algorithm and labelled accordingly. This gives the players perspective of the current meta depending on the grouped heroes and their current badges given. Interesting dynamics can be uncovered from toggling through filters and looking at the badges. 

One such example would be having the "Niche" cluster labelled as "Highest win rate" while having the "Meta" cluster labelled as "Highest appearance rate" mostly being a phenomena in high ranked games. This can be seen as Niche heroes having more of an impact as rank increases. (Niche heroes benefit in higher ranks)

Page has rank and week as a filter.

## Hero Statistics Page

<img width="1660" height="913" alt="app_herostats" src="https://github.com/user-attachments/assets/53e2d89c-aa91-43ed-9887-b293204f6ab0" />

Hero statistics page shows the statistics for all heroes in Dota2 for the selected week.

Statistics provided are such as: Appearance rate, win rate and win rate Rankings. This gives users a place to review and download data that this project is built on.

Page has rank and week as a filter.

# Orchestrating and Automating Pipeline

Pipeline architecture is quite straightforward, bronze layer ingests data from one endpoint and it is cleaned and modelled into one large table to be uploaded onto a database. Our data has to be ingested weekly as our project is meant to give weekly overviews on the game state.

We shall be using a weekly scheduled trigger on Airflow for scheduling and orchestration.

Incremental batch ingestion will be how we choose to ingest new data. We will be checking for an existence of data records on our database and start our data collection form the latest timestamp available. This ensures that data ingested will start from the week after our latest timestamp in our database, thus continuing our weekly data ingestion.

This project will have 3 Jobs/DAGs we can run:
   1. Historical Ingest - This provides a list of the earliest past 4 Saturdays at 00:00 and ingests data from the earliest Satuday in the list. The Historical ingest should only be done after "Clear Database" job(an empty database)
   2. Weekly Ingest - This is the main way we ingest data after having at least one set of weekly data on the database
   3. Clear Database - This truncates the entire database while preserving roles of tables/schemas on database

<img width="1914" height="536" alt="airflow_dags" src="https://github.com/user-attachments/assets/a2aa0d66-b7f5-409c-bb19-7504e0824489" />

## Historical Ingest

Historical ingest is done by a DAG that consists of 2 PythonOperators and 1 Python function.

DAG is shown as below:

```python
#DAG function: Starts uploads data 4 weeks ago
with DAG(
    dag_id="historical_ingest_4_weeks",
    schedule="@once",
    catchup=False,
    max_active_runs=1
) as dag:

    get_UNIX_sunday_task = PythonOperator(
        task_id="get_UNIX_sunday",
        python_callable=get_UNIX_sunday,
        op_kwargs={"weeks_back": 4}
    )

    main_task = PythonOperator(
        task_id="main",
        python_callable=main
    )

get_UNIX_sunday_task >> main_task
```

It runs in the following sequence:

   1. The PythonOperator "get_UNIX_sunday" obtains the earliest Saturday at 00:00 out of a list of the most recent 4. It then calls a python function "update_timestamp" that is not displayed in the shown DAG.

   2. The Python function "update_timestamp" updates a config file according to the obtained date by "get_UNIX_sunday". Dag runs the second PythonOperator known as "main"

   3. The PythonOperator "main" ingests data based on the config file's timestamp.

## Weekly Ingest

Weekly Ingest is done by a DAG that consists of 2 PythonOperators and 1 Python function.

DAG is shown as below:

```python
with DAG(
    dag_id="weekly_ingest",
    start_date=datetime(2026, 11, 6),
    schedule=timedelta(seconds=60),
    catchup=False,
    max_active_runs=1
) as dag:

    from_db_update_config_task = PythonOperator(
        task_id="from_db_update_config",
        python_callable=from_db_update_config
    )

    main_task = PythonOperator(
        task_id="main",
        python_callable=main
    )
```

It runs in the following sequence:

   1. The PythonOperator "from_db_update_config" obtains the latest timestamp from the database and checks the current time, if at least a week has passed, calls a python function "update_timestamp" that is not displayed in the shown DAG.

   2. The Python function "update_timestamp" runs and has been mentioned above.

   3. The PythonOperator "main" runs and has been mentioned above.

## Clear Database

Clear Database is done by a DAG that consists of 1 PythonOperator.

```python
#DAG function: Clears database
with DAG(
    dag_id="clear_database",
    schedule="@once",
    catchup=False,
    max_active_runs=1
) as dag:

    main_reset_task = PythonOperator(
        task_id="main_reset",
        python_callable=main_reset
    )
```

It runs in the following sequence:

   1. The PythonOperator "main_reset" truncates the "hero_stats" table on my connected database instead of resting it entirely. This is done to preserve the read and write roles available on the database for subsequent use.




