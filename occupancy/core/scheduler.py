"""
Background scheduler — runs the nightly auto-checkout.

Lives in core/ because it's infrastructure, not a feature: it wires a clock to a
piece of domain logic. The logic itself (auto_checkout_present_people) stays in
the board feature; this module only decides *when* it runs.

start_scheduler() is safe to call more than once — it no-ops if already running,
and the job uses a fixed id with replace_existing, so a double call can't create
two jobs.
"""

from apscheduler.schedulers.background import BackgroundScheduler

from ..board.service import auto_checkout_present_people

scheduler = BackgroundScheduler(timezone="Europe/London")


def run_daily_checkout():
    result = auto_checkout_present_people()
    print(
        f"Automatic checkout completed: {result['checked_out']} people "
        f"checked out at {result['timestamp']}"
    )


def start_scheduler():
    if scheduler.running:
        return
    scheduler.add_job(
        func=run_daily_checkout,
        trigger="cron",
        hour=21,
        minute=0,
        id="daily-auto-checkout",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    scheduler.start()
