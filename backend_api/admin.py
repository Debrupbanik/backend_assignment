from django.contrib import admin

from .models import CreditTransaction, Job, Tenant


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = ("name", "credit_balance", "api_key", "created_at")
    search_fields = ("name",)


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ("id", "tenant", "status", "cost", "idempotency_key", "created_at")
    list_filter = ("status", "tenant")


@admin.register(CreditTransaction)
class CreditTransactionAdmin(admin.ModelAdmin):
    list_display = ("id", "tenant", "job", "kind", "amount", "created_at")
    list_filter = ("kind", "tenant")
