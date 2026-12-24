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

import pendulum
from airflow.sdk import DAG, task, Variable
from airflow.providers.standard.sensors.python import PythonSensor


TZ = ZoneInfo("Asia/Tashkent")

default_args = {
    "owner": "data-team",
    "retries": 2,
    "retry_delay": pendulum.duration(minutes=5),
}

# helper functions
def business_date_of_run(logical_date) -> dt.date:
    local = logical_date.astimezone(TZ)
    run_day = dt.date(local.year, local.month, local.day)
    return run_day - dt.timedelta(days=1)

def get_conn():
    from airflow.providers.postgres.hooks.postgres import PostgresHook
    hook = PostgresHook(postgres_conn_id="urbancart_dw")
    return hook.get_conn()

def get_landing_dir() -> str:
    return Variable.get("urbancart_landing_dir", default="/opt/airflow/data/landing")

def check_sales_ready(logical_date=None) -> bool:
    from urbancart import files
    business_date = business_date_of_run(logical_date)
    min_share = float(Variable.get("urbancart_min_store_share", default="0.8"))
    return files.sales_ready(get_landing_dir(), business_date, min_share)


# DAG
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

    # sensor
    wait_for_sales = PythonSensor(
        task_id="wait_for_sales",
        python_callable=check_sales_ready,
        mode="reschedule",
        poke_interval=10*60,
        timeout=3*60*60,
    )

    # creating table
    @task
    def create_tables():
        from urbancart import warehouse
        conn = get_conn()
        try:
            warehouse.create_tables(conn)
        finally:
            conn.close()
        
    # loading day
    @task
    def load_sales(logical_date=None):
        from urbancart import files, transform, warehouse
        business_date = business_date_of_run(logical_date)
        landing = get_landing_dir()

        expected = files.expected_stores(landing, business_date)
        found = files.list_sales_files(landing, business_date)
        catalog = transform.load_catalog(landing)

        batches = {}
        for store_id in found:
            if store_id in expected:
                batches[store_id] = transform.read_sales_file(found[store_id], business_date, catalog)
        
        conn = get_conn()
        try:
            warehouse.load_sales(conn, business_date, batches)
        finally:
            conn.close()

        rows_loaded = 0
        for store_id in batches:
            rows_loaded = rows_loaded + len(batches[store_id].rows)

        return {
            "business_date": business_date.isoformat(),
            "stores": len(batches),
            "rows_loaded": rows_loaded,
        }

    # quality gate
    @task
    def check_quality(logical_date=None):
        from airflow.sdk.exceptions import AirflowFailException
        from urbancart import warehouse
        business_date = business_date_of_run(logical_date)
        max_rate = float(Variable.get("urbancart_max_reject_rate", default="0.05"))

        conn = get_conn()
        try: 
            problems = warehouse.check_quality(conn, business_date, max_rate)
        finally:
            conn.close()
        
        if problems:
            raise AirflowFailException("Quality gate failed for " + business_date.isoformat() + ": " + ", ".join(problems))
        
        print("Quality OK for", business_date)

    # mart
    @task
    def build_daily_summary(logical_date=None):
        from urbancart import warehouse
        business_date = business_date_of_run(logical_date)
        conn = get_conn()
        try:
            warehouse.build_daily_summary(conn, business_date)
        finally:
            conn.close()
        
    # report
    @task
    def write_report(logical_date=None):
        import json
        from pathlib import Path
        from urbancart import files, report
        business_date = business_date_of_run(logical_date)
        landing = get_landing_dir()

        expected = files.expected_stores(landing, business_date)
        found = files.list_sales_files(landing, business_date)

        conn = get_conn()
        try:
            data = report.build_report(conn, business_date, expected, found)
        finally:
            conn.close()

        reports_dir = Path(Variable.get("urbancart_reports_dir", default="/opt/airflow/reports"))
        reports_dir.mkdir(parents=True, exist_ok=True)
        out_path = reports_dir / (business_date.isoformat() + ".json")

        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

        print("Report written:", out_path)
        return str(out_path)

    create = create_tables()
    load = load_sales()
    check = check_quality()
    summary = build_daily_summary()
    rep = write_report()

    [wait_for_sales, create] >> load
    load >> check >> summary >> rep