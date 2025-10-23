from django.core.management.base import BaseCommand
from core.models import Product, Category, User, Business
from decimal import Decimal
import random


class Command(BaseCommand):
    help = 'Create sample products for testing'

    def handle(self, *args, **options):
        # Get or create a test user
        user, created = User.objects.get_or_create(
            email='test@example.com',
            defaults={
                'username': 'test@example.com',
                'first_name': 'Test',
                'last_name': 'User',
                'user_type': 'business'
            }
        )
        if created:
            user.set_password('testpass123')
            user.save()
            self.stdout.write(self.style.SUCCESS('Created test user'))

        # Get or create a test business
        business, created = Business.objects.get_or_create(
            name='Test Business',
            defaults={
                'owner': user,
                'description': 'A test business for sample products',
                'phone': '+263771234567',
                'email': 'business@example.com',
                'status': 'active'
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('Created test business'))

        # Get all categories
        categories = list(Category.objects.all())
        if not categories:
            self.stdout.write(self.style.ERROR('No categories found. Please run create_sample_categories first.'))
            return

        # Sample products data
        products_data = [
            {
                'name': 'Fresh Tomatoes',
                'description': 'Organic red tomatoes, freshly harvested from our farm',
                'price': Decimal('15.00'),
                'quantity': 100,
                'unit': 'kg',
                'location': 'Harare',
                'category': 'Agriculture'
            },
            {
                'name': 'Beef Steak',
                'description': 'Premium quality beef steak, perfect for grilling',
                'price': Decimal('25.00'),
                'quantity': 50,
                'unit': 'kg',
                'location': 'Bulawayo',
                'category': 'Restaurants'
            },
            {
                'name': 'Laptop Computer',
                'description': 'High-performance laptop for work and gaming',
                'price': Decimal('1200.00'),
                'quantity': 10,
                'unit': 'pieces',
                'location': 'Harare',
                'category': 'Technology'
            },
            {
                'name': 'Designer Dress',
                'description': 'Elegant designer dress for special occasions',
                'price': Decimal('150.00'),
                'quantity': 5,
                'unit': 'pieces',
                'location': 'Mutare',
                'category': 'Fashion'
            },
            {
                'name': 'Organic Face Cream',
                'description': 'Natural face cream with anti-aging properties',
                'price': Decimal('45.00'),
                'quantity': 20,
                'unit': 'bottles',
                'location': 'Harare',
                'category': 'Health & Beauty'
            },
            {
                'name': 'Online Course',
                'description': 'Comprehensive web development course',
                'price': Decimal('200.00'),
                'quantity': 100,
                'unit': 'seats',
                'location': 'Harare',
                'category': 'Education'
            },
            {
                'name': 'Safari Tour',
                'description': '3-day wildlife safari in Hwange National Park',
                'price': Decimal('500.00'),
                'quantity': 15,
                'unit': 'spots',
                'location': 'Bulawayo',
                'category': 'Tourism'
            },
            {
                'name': 'Car Service',
                'description': 'Complete car maintenance and service',
                'price': Decimal('80.00'),
                'quantity': 1,
                'unit': 'service',
                'location': 'Harare',
                'category': 'Automotive'
            },
            {
                'name': 'Office Space',
                'description': 'Modern office space in city center',
                'price': Decimal('800.00'),
                'quantity': 1,
                'unit': 'month',
                'location': 'Harare',
                'category': 'Real Estate'
            },
            {
                'name': 'Concert Tickets',
                'description': 'VIP tickets for upcoming music concert',
                'price': Decimal('75.00'),
                'quantity': 50,
                'unit': 'tickets',
                'location': 'Harare',
                'category': 'Entertainment'
            }
        ]

        created_count = 0
        for product_data in products_data:
            # Find the category
            try:
                category = Category.objects.get(name=product_data['category'])
            except Category.DoesNotExist:
                self.stdout.write(
                    self.style.WARNING(f'Category not found: {product_data["category"]}')
                )
                continue

            # Create the product
            product, created = Product.objects.get_or_create(
                name=product_data['name'],
                business=business,
                defaults={
                    'category': category,
                    'description': product_data['description'],
                    'price': product_data['price'],
                    'quantity': product_data['quantity'],
                    'unit': product_data['unit'],
                    'location': product_data['location'],
                    'status': 'available',
                    'is_organic': random.choice([True, False]),
                    'is_featured': random.choice([True, False]),
                    'type': 'product'
                }
            )
            
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Created product: {product.name} (Category: {category.name})')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'Product already exists: {product.name}')
                )

        self.stdout.write(
            self.style.SUCCESS(f'Successfully created {created_count} new products')
        ) 