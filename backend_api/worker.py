import random
import time
from concurrent.futures import ThreadPoolExecutor

from django.db import close_old_connections, transaction
from django.db.models import F

from .models import CreditTransaction, Job, Tenant

executor = ThreadPoolExecutor(max_workers=4)


def process_job(job_id):
    close_old_connections()
    try:
        job = Job.objects.filter(id=job_id).first()
        if not job:
            return

        Job.objects.filter(id=job_id, status=Job.Status.PENDING).update(
            status=Job.Status.PROCESSING
        )

        try:
            time.sleep(1)
            if random.random() < 0.25:
                raise RuntimeError("Mock processor failed")

            result = {"message": "Job completed", "payload": job.payload}
            Job.objects.filter(id=job_id).update(
                status=Job.Status.COMPLETED,
                result=result,
            )
        except Exception as exc:
            with transaction.atomic():
                updated = (
                    Job.objects.filter(id=job_id)
                    .exclude(status=Job.Status.FAILED)
                    .update(
                        status=Job.Status.FAILED,
                        error_message=str(exc),
                    )
                )
                if updated:
                    Tenant.objects.filter(id=job.tenant_id).update(
                        credit_balance=F("credit_balance") + job.cost
                    )
                    CreditTransaction.objects.create(
                        tenant_id=job.tenant_id,
                        job_id=job.id,
                        kind=CreditTransaction.Kind.REFUND,
                        amount=job.cost,
                        note="Refund for failed job",
                    )
    finally:
        close_old_connections()


def enqueue_job(job_id):
    executor.submit(process_job, job_id)
