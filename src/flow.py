import subprocess
import sys
import time
import ingest
import transform
from pathlib import Path
from prefect import flow, task


ROOT = Path(__file__).resolve().parent.parent

@task(retries=3, retry_delay_seconds=60)
def load():
    ingest.run(days=92)

@task
def build_tables():
    transform.run()

@task
def retrain_if_old():
    model = ROOT / "model.joblib"
    if not model.exists() or time.time() - model.stat().st_mtime > 7 * 86400:
        print("Model is missing or over 7 days old. Retraining...")
        subprocess.run([sys.executable, "src/train.py"], cwd=ROOT, check=True)
    else:
        print("Model is recent. Skipping training.")

@flow(log_prints=True)
def daily_pipeline():
    load()
    build_tables()
    retrain_if_old()

if __name__ == "__main__":
    daily_pipeline()  # run now
    daily_pipeline.serve(name="daily", cron="0 1 * * *")  # then daily