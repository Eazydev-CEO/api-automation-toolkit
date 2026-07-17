"""
Scheduled job runner.

``run_job`` is deliberately independent of *how* it gets called — a button in
the UI, ``manage.py run_due_jobs`` from cron, or a Celery beat task can all
invoke it. It executes the job's request through the logged retry engine and
updates the job's run bookkeeping.
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Optional

from django.utils import timezone

from apps.integrations.models import RequestLog
from apps.integrations.services import execute_and_log
from apps.jobs.models import JobStatus, ScheduledJob


@dataclass
class JobRunResult:
    job: ScheduledJob
    ok: bool
    log: Optional[RequestLog]
    message: str


def run_job(job: ScheduledJob, *, sleep_func=time.sleep) -> JobRunResult:
    """Execute a job once and persist its outcome. Never raises."""
    now = timezone.now()

    if job.client is None:
        job.last_run = now
        job.last_status = JobStatus.FAILED
        job.last_result = "No API client configured for this job."
        job.next_run = job.compute_next_run(from_time=now)
        job.save(update_fields=["last_run", "last_status", "last_result", "next_run", "updated_at"])
        return JobRunResult(job=job, ok=False, log=None, message=job.last_result)

    try:
        log, result = execute_and_log(
            job.client, job.method, job.endpoint or "", sleep_func=sleep_func
        )
        ok = result.ok
        message = (
            f"{result.status_code} in {result.elapsed_ms} ms"
            if ok
            else f"Failed: {result.error or 'unknown error'}"
        )
    except Exception as exc:  # pragma: no cover - defensive
        log, ok, message = None, False, f"Runner error: {exc}"

    job.last_run = now
    job.last_status = JobStatus.SUCCESS if ok else JobStatus.FAILED
    job.last_result = message
    job.next_run = job.compute_next_run(from_time=now)
    job.save(update_fields=["last_run", "last_status", "last_result", "next_run", "updated_at"])

    return JobRunResult(job=job, ok=ok, log=log, message=message)


def run_due_jobs(*, sleep_func=time.sleep) -> list[JobRunResult]:
    """
    Run every active job whose ``next_run`` is in the past. This is the exact
    entrypoint a cron job / Celery beat schedule would call periodically.
    """
    due = [job for job in ScheduledJob.objects.filter(is_active=True) if job.is_due]
    return [run_job(job, sleep_func=sleep_func) for job in due]
