from django.core.management.base import BaseCommand

from backend_api.models import Tenant


class Command(BaseCommand):
    def handle(self, *args, **options):
        samples = [
            {"name": "Acme Corp", "credit_balance": 10},
            {"name": "Globex Inc", "credit_balance": 5},
        ]

        for item in samples:
            tenant, created = Tenant.objects.get_or_create(
                name=item["name"],
                defaults={"credit_balance": item["credit_balance"]},
            )
            action = "Created" if created else "Existing"
            self.stdout.write(
                f"{action}: {tenant.name} | credits={tenant.credit_balance} | api_key={tenant.api_key}"
            )
