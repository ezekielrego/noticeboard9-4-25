from django.core.management.base import BaseCommand
from core.models import Notification, User
from django.utils import timezone

class Command(BaseCommand):
    help = 'Create a test notification for a user'

    def add_arguments(self, parser):
        parser.add_argument('user_id', type=int, help='User ID to create notification for')
        parser.add_argument('--type', type=str, default='system', help='Notification type')
        parser.add_argument('--title', type=str, default='Test Notification', help='Notification title')
        parser.add_argument('--message', type=str, default='This is a test notification', help='Notification message')

    def handle(self, *args, **options):
        try:
            user = User.objects.get(id=options['user_id'])
            
            notification = Notification.objects.create(
                notification_type=options['type'],
                title=options['title'],
                message=options['message'],
                is_read=False
            )
            notification.users.add(user)
            
            self.stdout.write(
                self.style.SUCCESS(f'Successfully created notification for user {user.username}')
            )
            
        except User.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f'User with ID {options["user_id"]} does not exist')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error creating notification: {e}')
            ) 