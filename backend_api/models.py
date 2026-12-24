import secrets
import uuid

from django.db import models


def generate_api_key():
    return secrets.token_hex(24)


class Tenant(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=120)
    api_key = models.CharField(
        max_length=64,
        unique=True,
        db_index=True,
        default=generate_api_key,
    )
    credit_balance = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(credit_balance__gte=0),
                name="tenant_credit_balance_non_negative",
            ),
        ]

    def __str__(self):
        return f"{self.name} ({self.credit_balance} credits)"


class Job(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PROCESSING = "PROCESSING", "Processing"
        COMPLETED = "COMPLETED", "Completed"
        FAILED = "FAILED", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="jobs")
    idempotency_key = models.CharField(max_length=128)
    payload = models.JSONField(default=dict, blank=True)
    cost = models.PositiveIntegerField(default=1)
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    result = models.JSONField(null=True, blank=True)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "idempotency_key"],
                name="unique_job_idempotency_per_tenant",
            ),
        ]

    def __str__(self):
        return f"{self.id} [{self.status}]"


class CreditTransaction(models.Model):
    class Kind(models.TextChoices):
        TOPUP = "TOPUP", "Top-up"
        DEBIT = "DEBIT", "Debit"
        REFUND = "REFUND", "Refund"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(
        Tenant, on_delete=models.CASCADE, related_name="transactions"
    )
    job = models.ForeignKey(
        Job,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transactions",
    )
    kind = models.CharField(max_length=10, choices=Kind.choices)
    amount = models.PositiveIntegerField()
    note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["job", "kind"],
                condition=models.Q(kind="REFUND"),
                name="unique_refund_per_job",
            ),
        ]

    def __str__(self):
        return f"{self.kind} {self.amount} ({self.tenant.name})"
