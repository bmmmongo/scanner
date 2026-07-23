from apscheduler.schedulers.background import BackgroundScheduler
from .taps import auto_checkout_present_people

scheduler = BackgroundScheduler(timezone="Europe/London")


def run_daily_checkout():
    result = auto_checkout_present_people()

    print(
        f"Automatic checkout completed: "
        f"{result['checked_out']} people checked out "
        f"at {result['timestamp']}"
    )


def start_scheduler():
    if scheduler.running:
        return

    scheduler.add_job(
        func=run_daily_checkout,
        trigger="cron",
        hour=21,
        minute=00,
        id="daily-auto-checkout",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )

    scheduler.start()