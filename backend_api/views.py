from django.db import IntegrityError, transaction
from django.db.models import F
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .authentication import ApiKeyAuthentication
from .models import CreditTransaction, Job, Tenant
from .serializers import JobSerializer
from .worker import enqueue_job


class JobCreateView(APIView):
    authentication_classes = [ApiKeyAuthentication]
    permission_classes = [AllowAny]

    def post(self, request):
        tenant = request.user
        idempotency_key = request.headers.get("Idempotency-Key")
        if not idempotency_key:
            return Response(
                {"error": "Idempotency-Key header is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        payload = request.data if isinstance(request.data, dict) else {}

        existing = Job.objects.filter(
            tenant=tenant, idempotency_key=idempotency_key
        ).first()
        if existing:
            if existing.payload != payload:
                return Response(
                    {"error": "Idempotency-Key already used with a different payload."},
                    status=status.HTTP_409_CONFLICT,
                )
            return Response(JobSerializer(existing).data, status=status.HTTP_200_OK)

        try:
            with transaction.atomic():
                updated = Tenant.objects.filter(
                    id=tenant.id, credit_balance__gte=1
                ).update(credit_balance=F("credit_balance") - 1)
                if updated == 0:
                    return Response(
                        {"error": "Insufficient credits."},
                        status=status.HTTP_402_PAYMENT_REQUIRED,
                    )

                job = Job.objects.create(
                    tenant=tenant,
                    idempotency_key=idempotency_key,
                    payload=payload,
                    cost=1,
                    status=Job.Status.PENDING,
                )
                CreditTransaction.objects.create(
                    tenant=tenant,
                    job=job,
                    kind=CreditTransaction.Kind.DEBIT,
                    amount=1,
                    note="Job submission",
                )
                transaction.on_commit(lambda: enqueue_job(job.id))
        except IntegrityError:
            existing = Job.objects.filter(
                tenant=tenant, idempotency_key=idempotency_key
            ).first()
            if existing:
                if existing.payload != payload:
                    return Response(
                        {"error": "Idempotency-Key already used with a different payload."},
                        status=status.HTTP_409_CONFLICT,
                    )
                return Response(JobSerializer(existing).data, status=status.HTTP_200_OK)
            raise

        return Response(JobSerializer(job).data, status=status.HTTP_201_CREATED)


class JobDetailView(APIView):
    authentication_classes = [ApiKeyAuthentication]
    permission_classes = [AllowAny]

    def get(self, request, job_id):
        job = Job.objects.filter(id=job_id, tenant=request.user).first()
        if not job:
            return Response(
                {"error": "Job not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(JobSerializer(job).data, status=status.HTTP_200_OK)
