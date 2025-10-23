from django.core.management.base import BaseCommand
from core.models import Category


class Command(BaseCommand):
    help = 'Create sample categories for testing'

    def handle(self, *args, **options):
        # Sample categories data
        categories_data = [
            {
                'name': 'Agriculture',
                'slug': 'agriculture',
                'description': 'Farming and agricultural products',
                'icon': '🌾',
                'color': '#4CAF50'
            },
            {
                'name': 'Restaurants',
                'slug': 'restaurants',
                'description': 'Food and dining establishments',
                'icon': '🍽️',
                'color': '#FF9800'
            },
            {
                'name': 'Technology',
                'slug': 'technology',
                'description': 'Tech products and services',
                'icon': '💻',
                'color': '#2196F3'
            },
            {
                'name': 'Fashion',
                'slug': 'fashion',
                'description': 'Clothing and accessories',
                'icon': '👗',
                'color': '#E91E63'
            },
            {
                'name': 'Health & Beauty',
                'slug': 'health-beauty',
                'description': 'Health and beauty products',
                'icon': '💄',
                'color': '#9C27B0'
            },
            {
                'name': 'Education',
                'slug': 'education',
                'description': 'Educational services and products',
                'icon': '📚',
                'color': '#3F51B5'
            },
            {
                'name': 'Tourism',
                'slug': 'tourism',
                'description': 'Travel and tourism services',
                'icon': '✈️',
                'color': '#00BCD4'
            },
            {
                'name': 'Automotive',
                'slug': 'automotive',
                'description': 'Cars and automotive services',
                'icon': '🚗',
                'color': '#607D8B'
            },
            {
                'name': 'Real Estate',
                'slug': 'real-estate',
                'description': 'Property and real estate services',
                'icon': '🏠',
                'color': '#795548'
            },
            {
                'name': 'Entertainment',
                'slug': 'entertainment',
                'description': 'Entertainment and leisure',
                'icon': '🎬',
                'color': '#FF5722'
            }
        ]

        created_count = 0
        for category_data in categories_data:
            category, created = Category.objects.get_or_create(
                slug=category_data['slug'],
                defaults=category_data
            )
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Created category: {category.name}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'Category already exists: {category.name}')
                )

        self.stdout.write(
            self.style.SUCCESS(f'Successfully created {created_count} new categories')
        ) 