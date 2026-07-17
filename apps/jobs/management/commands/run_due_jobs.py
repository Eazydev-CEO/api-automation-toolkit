"""
`python manage.py run_due_jobs`

The scheduler entrypoint. Wire this into cron / Celery beat / a Kubernetes
CronJob to drive the toolkit's scheduled jobs, e.g.::

    */5 * * * * python manage.py run_due_jobs

It reuses the exact same ``run_job`` service the dashboard's manual trigger
uses, so behaviour is identical whether a human or a scheduler runs a job.
"""
from django.core.management.base import BaseCommand

from apps.jobs.services import run_due_jobs


class Command(BaseCommand):
    help = "Run every active scheduled job whose next_run time has passed."

    def handle(self, *args, **options):
        results = run_due_jobs()
        if not results:
            self.stdout.write("No jobs were due.")
            return
        for result in results:
            style = self.style.SUCCESS if result.ok else self.style.ERROR
            self.stdout.write(style(f"  {result.job.name}: {result.message}"))
        self.stdout.write(self.style.SUCCESS(f"\nRan {len(results)} due job(s)."))
