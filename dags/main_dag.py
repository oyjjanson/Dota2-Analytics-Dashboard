# %%
import sys
import os
from datetime import datetime, timedelta
from datetime import datetime
from airflow import DAG
from airflow.operators.python import PythonOperator
from pathlib import Path

#Able to import files in dir above
sys.path.append("/opt/airflow/project")

from main import main
from main_startchange import start_change
from main_reset import main_reset

from pythonOperators import from_db_update_config, get_UNIX_sunday, one_week_check

import config


def write_hello():

    dag_folder = os.path.dirname(os.path.abspath(__file__))

    file_path = os.path.join(dag_folder, "hello_world.txt")

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with open(file_path, "a") as file:
        file.write(f"Hello World - {timestamp}\n")

"""
with DAG(
    dag_id="hello_world_test",
    start_date=datetime(2026, 11, 5),
    schedule=timedelta(seconds=1),
    catchup=False,
    max_active_runs=1
) as dag:

    hello_task = PythonOperator(
        task_id="write_hello_world",
        python_callable=write_hello
    )
# %%
"""

with DAG(
    dag_id="main",
    start_date=datetime(2026, 11, 6),
    schedule=timedelta(seconds=60),
    catchup=False,
    max_active_runs=1
) as dag:
    
    one_week_check_task = PythonOperator(
        task_id="one_week_check",
        python_callable=one_week_check
    )
    
    from_db_update_config_task = PythonOperator(
        task_id="from_db_update_config",
        python_callable=from_db_update_config
    )

    main_task = PythonOperator(
        task_id="main",
        python_callable=main
    )

#one_week_check_task >> from_db_update_config_task >> main_task
from_db_update_config_task >> main_task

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

#DAG function: Starts uploads data 4 months ago
with DAG(
    dag_id="start_4_mon",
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


