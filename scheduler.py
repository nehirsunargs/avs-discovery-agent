import schedule
import time
from main import run_pipeline

def job():
    print("Running weekly AVS discovery...")
    run_pipeline()

# Run every Monday at 9am
schedule.every().monday.at("09:00").do(job)

# Also run immediately on start
run_pipeline()

while True:
    schedule.run_pending()
    time.sleep(3600)  # check every hour