"""
UrbanCart daily sales pipeline (Week 3).

Every day at 06:00 Tashkent time, load yesterday's POS files into the warehouse, check the data
quality, publish the mart and write the daily report. Requirements: TASKS.md, T8-T10.

Tasks:   [wait_for_sales, create_tables] >> load_sales >> check_quality >> build_daily_summary >> write_report

Useful imports (Airflow 3):
    import pendulum
    from airflow.sdk import DAG, task, Variable
    from airflow.exceptions import AirflowFailException
    from airflow.providers.standard.sensors.python import PythonSensor
    from airflow.providers.postgres.hooks.postgres import PostgresHook

Your pipeline code is the `urbancart` package in include/ (it's on PYTHONPATH):
    from urbancart import files, transform, warehouse, report
"""
from __future__ import annotations
import datetime as dt
from zoneinfo import ZoneInfo

from urbancart import parsing
import pendulum
from airflow.sdk import DAG, task

TZ = ZoneInfo("Asia/Tashkent")

default_args = {
    "owner": "data-team",
    "retries": 2,
    "retry_delay": pendulum.duration(minutes=5),
}

def business_date_of_run(logical_date) -> dt.date:
    local = logical_date.astimezone(TZ)
    run_day = dt.date(local.year, local.month, local.day)
    return run_day - dt.timedelta(days=1)

with DAG(
    dag_id="urbancart_daily",
    schedule="0 6 * * *",
    start_date=pendulum.datetime(2026, 12, 2, tz="Asia/Tashkent"),
    end_date=pendulum.datetime(2026, 12, 15, 6, tz="Asia/Tashkent"),
    catchup=True,
    max_active_runs=1,
    default_args=default_args,
    tags=["urbancart"],
) as dag:

    @task
    def show_business_date(logical_date=None):
        business_date = business_date_of_run(logical_date)
        print("logical date :", logical_date)
        print("business date:", business_date)

    show_business_date()