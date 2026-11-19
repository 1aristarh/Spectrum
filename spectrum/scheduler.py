from apscheduler.schedulers.background import BackgroundScheduler


def start(app):
    """Run the data update once a day at 03:00. Enabled with SCHEDULER=1 (off in tests and by default)."""
    from .updater import run_update

    def job():
        with app.app_context():
            app.logger.info("daily update: %s", run_update())

    sched = BackgroundScheduler(daemon=True)
    sched.add_job(job, "cron", hour=3, minute=0, id="daily-update", misfire_grace_time=3600, coalesce=True)
    sched.start()
    return sched
