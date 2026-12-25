from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from django.db import close_old_connections
from django.test import TransactionTestCase
from rest_framework.test import APIClient

from .models import CreditTransaction, Job, Tenant
from .worker import process_job


class JobApiTests(TransactionTestCase):
    def setUp(self):
        self.tenant = Tenant.objects.create(name="Acme Corp", credit_balance=1)
        self.other_tenant = Tenant.objects.create(name="Globex Inc", credit_balance=5)

    @patch("backend_api.views.enqueue_job")
    def test_concurrent_job_submissions_with_one_credit(self, mock_enqueue):
        def submit_job(index):
            close_old_connections()
            try:
                client = APIClient()
                response = client.post(
                    "/api/jobs/",
                    data={"report": f"item-{index}"},
                    format="json",
                    HTTP_X_API_KEY=self.tenant.api_key,
                    HTTP_IDEMPOTENCY_KEY=f"key-{index}",
                )
                return response.status_code
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=5) as pool:
            statuses = list(pool.map(submit_job, range(5)))

        self.tenant.refresh_from_db()
        self.assertEqual(statuses.count(201), 1)
        self.assertEqual(statuses.count(402), 4)
        self.assertEqual(self.tenant.credit_balance, 0)
        self.assertEqual(Job.objects.filter(tenant=self.tenant).count(), 1)

    @patch("backend_api.views.enqueue_job")
    def test_idempotency_returns_same_job_and_409_on_different_payload(self, mock_enqueue):
        client = APIClient()
        headers = {
            "HTTP_X_API_KEY": self.other_tenant.api_key,
            "HTTP_IDEMPOTENCY_KEY": "same-key",
        }

        first = client.post("/api/jobs/", data={"report": "sales"}, format="json", **headers)
        second = client.post("/api/jobs/", data={"report": "sales"}, format="json", **headers)
        conflict = client.post("/api/jobs/", data={"report": "expenses"}, format="json", **headers)

        self.other_tenant.refresh_from_db()
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(first.data["id"], second.data["id"])
        self.assertEqual(conflict.status_code, 409)
        self.assertEqual(self.other_tenant.credit_balance, 4)

    @patch("backend_api.views.enqueue_job")
    def test_tenant_cannot_view_another_tenants_job(self, mock_enqueue):
        client = APIClient()
        created = client.post(
            "/api/jobs/",
            data={"report": "private"},
            format="json",
            HTTP_X_API_KEY=self.tenant.api_key,
            HTTP_IDEMPOTENCY_KEY="private-key",
        )
        job_id = created.data["id"]

        own_get = client.get(
            f"/api/jobs/{job_id}/",
            HTTP_X_API_KEY=self.tenant.api_key,
        )
        other_get = client.get(
            f"/api/jobs/{job_id}/",
            HTTP_X_API_KEY=self.other_tenant.api_key,
        )

        self.assertEqual(own_get.status_code, 200)
        self.assertEqual(other_get.status_code, 404)

    @patch("backend_api.worker.time.sleep")
    @patch("backend_api.worker.random.random", return_value=0.0)
    def test_failed_job_refunds_credit_once(self, mock_random, mock_sleep):
        with patch("backend_api.views.enqueue_job"):
            client = APIClient()
            response = client.post(
                "/api/jobs/",
                data={"report": "fail-case"},
                format="json",
                HTTP_X_API_KEY=self.tenant.api_key,
                HTTP_IDEMPOTENCY_KEY="fail-key",
            )

        job_id = response.data["id"]
        process_job(job_id)

        job = Job.objects.get(id=job_id)
        self.tenant.refresh_from_db()
        refunds = CreditTransaction.objects.filter(
            job=job, kind=CreditTransaction.Kind.REFUND
        ).count()

        self.assertEqual(job.status, Job.Status.FAILED)
        self.assertEqual(self.tenant.credit_balance, 1)
        self.assertEqual(refunds, 1)
