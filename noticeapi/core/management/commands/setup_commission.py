from django.core.management.base import BaseCommand
from core.models import Commission

class Command(BaseCommand):
    help = 'Set up default commission for ticket sales'

    def handle(self, *args, **options):
        # Check if commission already exists
        if Commission.objects.exists():
            self.stdout.write(
                self.style.WARNING('Commission already exists. Skipping setup.')
            )
            return

        # Create default commission
        commission = Commission.objects.create(
            name='Default Ticket Commission',
            rate=5.00,  # 5%
            fixed_amount=2.50,  # $2.50
            is_active=True
        )

        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully created commission: {commission.name} - {commission.rate}% + ${commission.fixed_amount}'
            )
        ) 