import random
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from noticeapp.models import NoticeUser, Listing, PremiumListing


class Command(BaseCommand):
    help = 'Create sample listings and premium listings for testing auto likes'

    def add_arguments(self, parser):
        parser.add_argument(
            '--listings',
            type=int,
            default=20,
            help='Number of regular listings to create (default: 20)'
        )
        parser.add_argument(
            '--premium',
            type=int,
            default=5,
            help='Number of premium listings to create (default: 5)'
        )

    def handle(self, *args, **options):
        listings_count = options['listings']
        premium_count = options['premium']
        
        self.stdout.write(f"Creating {listings_count} regular listings and {premium_count} premium listings...")
        
        # Create regular listings
        regular_listings = self.create_regular_listings(listings_count)
        
        # Create premium listings
        premium_listings = self.create_premium_listings(premium_count)
        
        self.stdout.write(self.style.SUCCESS(
            f"Successfully created {len(regular_listings)} regular listings and {len(premium_listings)} premium listings"
        ))

    def create_regular_listings(self, count):
        """Create sample regular listings"""
        listings = []
        sample_titles = [
            "Best Pizza in Town",
            "Professional Photography Services",
            "Car Repair & Maintenance",
            "Home Cleaning Services",
            "Tutoring Services",
            "Event Planning",
            "Graphic Design Studio",
            "Fitness Training",
            "Pet Grooming",
            "IT Support Services",
            "Restaurant & Catering",
            "Real Estate Agency",
            "Beauty Salon",
            "Legal Services",
            "Accounting Firm",
            "Marketing Agency",
            "Construction Company",
            "Travel Agency",
            "Insurance Services",
            "Consulting Firm"
        ]
        
        for i in range(count):
            try:
                # Create listing with random wp_listing_id
                wp_id = random.randint(1000, 9999)
                
                # Check if listing already exists
                if Listing.objects.filter(wp_listing_id=wp_id).exists():
                    wp_id = random.randint(10000, 99999)
                
                title = random.choice(sample_titles)
                if count > len(sample_titles):
                    title = f"{title} #{i+1}"
                
                # Random creation date (some new, some old)
                if random.random() < 0.3:  # 30% chance of being new
                    created_time = timezone.now() - timedelta(days=random.randint(1, 7))
                else:
                    created_time = timezone.now() - timedelta(days=random.randint(8, 90))
                
                listing = Listing.objects.create(
                    wp_listing_id=wp_id,
                    title=title,
                    last_seen_at=created_time
                )
                listings.append(listing)
                
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Error creating listing {i+1}: {e}"))
        
        return listings

    def create_premium_listings(self, count):
        """Create sample premium listings"""
        premium_listings = []
        premium_titles = [
            "Premium Restaurant Experience",
            "Luxury Spa Services",
            "High-End Real Estate",
            "Executive Consulting",
            "VIP Event Planning",
            "Premium Car Dealership",
            "Luxury Travel Services",
            "Executive Fitness Training",
            "Premium Legal Services",
            "High-End Photography"
        ]
        
        for i in range(count):
            try:
                # Create premium listing with random wp_listing_id
                wp_id = random.randint(2000, 9999)
                
                # Check if premium listing already exists
                if PremiumListing.objects.filter(wp_listing_id=wp_id).exists():
                    wp_id = random.randint(20000, 99999)
                
                title = random.choice(premium_titles)
                if count > len(premium_titles):
                    title = f"{title} #{i+1}"
                
                # Create the premium listing
                premium_listing = PremiumListing.objects.create(
                    wp_listing_id=wp_id,
                    title=title,
                    priority=random.randint(1, 10),
                    active=True
                )
                
                # Create corresponding regular listing if it doesn't exist
                listing, created = Listing.objects.get_or_create(
                    wp_listing_id=wp_id,
                    defaults={
                        'title': title,
                        'last_seen_at': timezone.now() - timedelta(days=random.randint(1, 30))
                    }
                )
                
                premium_listings.append(premium_listing)
                
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Error creating premium listing {i+1}: {e}"))
        
        return premium_listings
