from prefect import flow, task
import ingest
import transform

@task(retries=3, retry_delay_seconds=60)
def load():
    ingest.run(days=92)

@task
def build_tables():
    transform.run()

@flow(log_prints=True)
def daily_pipeline():
    load()
    build_tables()

if __name__ == "__main__":
    daily_pipeline()  # run now
    daily_pipeline.serve(name="daily", cron="0 1 * * *")  # then daily