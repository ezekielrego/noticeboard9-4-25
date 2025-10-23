import random
import secrets
from datetime import datetime, timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.contrib.auth.hashers import make_password
from noticeapp.models import NoticeUser, Listing, PremiumListing


class Command(BaseCommand):
    help = 'Automatically add pokfruito to listings with priority system'

    def add_arguments(self, parser):
        parser.add_argument(
            '--pokfruito-per-run',
            type=int,
            default=10,
            help='Number of pokfruito to add per run (default: 10)'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be done without actually adding pokfruito'
        )

    def handle(self, *args, **options):
        pokfruito_per_run = options['pokfruito_per_run']
        dry_run = options['dry_run']
        
        self.stdout.write(f"Starting automated pokfruito process...")
        self.stdout.write(f"Pokfruito per run: {pokfruito_per_run}")
        self.stdout.write(f"Dry run: {dry_run}")
        
        # Get listings with priority system
        listings_to_pokfruito = self.get_listings_for_pokfruito(pokfruito_per_run)
        
        if not listings_to_pokfruito:
            self.stdout.write(self.style.WARNING("No listings available for pokfruito"))
            return
        
        self.stdout.write(f"Found {len(listings_to_pokfruito)} listings to pokfruito")
        
        # Add pokfruito (increment manual_likes)
        pokfruito_added = 0
        for listing in listings_to_pokfruito:
            if self.add_pokfruito_to_listing(listing, dry_run):
                pokfruito_added += 1
                self.stdout.write(f"Added pokfruito to listing {listing.wp_listing_id} ({listing.title[:50]}...)")
        
        self.stdout.write(self.style.SUCCESS(f"Successfully added {pokfruito_added} pokfruito"))


    def get_listings_for_pokfruito(self, pokfruito_per_run):
        """Get listings to pokfruito based on priority system"""
        listings_to_pokfruito = []
        
        # Priority 1: Sponsored listings (PremiumListing)
        sponsored_listings = self.get_sponsored_listings()
        self.stdout.write(f"Found {len(sponsored_listings)} sponsored listings")
        
        # Priority 2: New listings (created in last 7 days)
        new_listings = self.get_new_listings()
        self.stdout.write(f"Found {len(new_listings)} new listings")
        
        # Priority 3: All other listings
        other_listings = self.get_other_listings()
        self.stdout.write(f"Found {len(other_listings)} other listings")
        
        # Distribute pokfruito with priority
        # 60% to sponsored, 30% to new, 10% to others
        sponsored_count = int(pokfruito_per_run * 0.6)
        new_count = int(pokfruito_per_run * 0.3)
        other_count = pokfruito_per_run - sponsored_count - new_count
        
        # Add sponsored listings first
        if sponsored_listings and sponsored_count > 0:
            selected_sponsored = random.sample(
                sponsored_listings, 
                min(sponsored_count, len(sponsored_listings))
            )
            listings_to_pokfruito.extend(selected_sponsored)
        
        # Add new listings
        if new_listings and new_count > 0:
            selected_new = random.sample(
                new_listings, 
                min(new_count, len(new_listings))
            )
            listings_to_pokfruito.extend(selected_new)
        
        # Add other listings
        if other_listings and other_count > 0:
            selected_other = random.sample(
                other_listings, 
                min(other_count, len(other_listings))
            )
            listings_to_pokfruito.extend(selected_other)
        
        # If we don't have enough from priority groups, fill with random from all
        if len(listings_to_pokfruito) < pokfruito_per_run:
            all_listings = list(set(sponsored_listings + new_listings + other_listings))
            remaining_needed = pokfruito_per_run - len(listings_to_pokfruito)
            
            # Remove already selected listings
            already_selected_ids = [l.wp_listing_id for l in listings_to_pokfruito]
            available_listings = [l for l in all_listings if l.wp_listing_id not in already_selected_ids]
            
            if available_listings:
                additional_selections = random.sample(
                    available_listings,
                    min(remaining_needed, len(available_listings))
                )
                listings_to_pokfruito.extend(additional_selections)
        
        return listings_to_pokfruito[:pokfruito_per_run]

    def get_sponsored_listings(self):
        """Get active sponsored listings"""
        try:
            premium_listings = PremiumListing.objects.filter(
                active=True,
                wp_listing_id__isnull=False
            ).order_by('-priority', '-created_at')
            
            sponsored_listings = []
            for premium in premium_listings:
                try:
                    listing = Listing.objects.get(wp_listing_id=premium.wp_listing_id)
                    sponsored_listings.append(listing)
                except Listing.DoesNotExist:
                    # Create listing if it doesn't exist
                    listing = Listing.objects.create(
                        wp_listing_id=premium.wp_listing_id,
                        title=premium.title
                    )
                    sponsored_listings.append(listing)
            
            return sponsored_listings
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error getting sponsored listings: {e}"))
            return []

    def get_new_listings(self):
        """Get listings created in the last 7 days"""
        try:
            seven_days_ago = timezone.now() - timedelta(days=7)
            new_listings = Listing.objects.filter(
                last_seen_at__gte=seven_days_ago
            ).exclude(
                wp_listing_id__in=PremiumListing.objects.filter(
                    active=True,
                    wp_listing_id__isnull=False
                ).values_list('wp_listing_id', flat=True)
            )
            return list(new_listings)
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error getting new listings: {e}"))
            return []

    def get_other_listings(self):
        """Get all other listings (not sponsored, not new)"""
        try:
            seven_days_ago = timezone.now() - timedelta(days=7)
            other_listings = Listing.objects.filter(
                last_seen_at__lt=seven_days_ago
            ).exclude(
                wp_listing_id__in=PremiumListing.objects.filter(
                    active=True,
                    wp_listing_id__isnull=False
                ).values_list('wp_listing_id', flat=True)
            )
            return list(other_listings)
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error getting other listings: {e}"))
            return []

    def add_pokfruito_to_listing(self, listing, dry_run=False):
        """Add pokfruito to a listing by incrementing manual_likes"""
        try:
            if not dry_run:
                # Increment the manual_likes field
                listing.manual_likes = (listing.manual_likes or 0) + 1
                listing.save(update_fields=['manual_likes'])
            
            return True
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error adding pokfruito to listing {listing.wp_listing_id}: {e}"))
            return False
