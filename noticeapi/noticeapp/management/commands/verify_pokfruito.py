from django.core.management.base import BaseCommand
from noticeapp.models import Like, Listing, PremiumListing, NoticeUser


class Command(BaseCommand):
    help = 'Verify the automated pokfruito system'

    def handle(self, *args, **options):
        # Count total likes
        total_likes = Like.objects.count()
        self.stdout.write(f"Total user likes: {total_likes}")

        # Show recent likes
        self.stdout.write("\nRecent user likes:")
        for like in Like.objects.all()[:5]:
            self.stdout.write(f"  Listing {like.listing.wp_listing_id}: {like.user.display_name} at {like.created_at}")

        # Count listings and manual likes
        total_listings = Listing.objects.count()
        premium_listings = PremiumListing.objects.count()
        total_manual_likes = sum(listing.manual_likes or 0 for listing in Listing.objects.all())
        
        self.stdout.write(f"\nTotal listings: {total_listings}")
        self.stdout.write(f"Premium listings: {premium_listings}")
        self.stdout.write(f"Total manual likes (pokfruito): {total_manual_likes}")
        
        # Show likes by listing
        self.stdout.write("\nLikes by listing:")
        for listing in Listing.objects.all()[:10]:
            user_likes_count = Like.objects.filter(listing=listing).count()
            manual_likes_count = listing.manual_likes or 0
            total_likes_count = user_likes_count + manual_likes_count
            is_premium = PremiumListing.objects.filter(wp_listing_id=listing.wp_listing_id, active=True).exists()
            premium_text = " (PREMIUM)" if is_premium else ""
            self.stdout.write(f"  Listing {listing.wp_listing_id}: {total_likes_count} total ({user_likes_count} user + {manual_likes_count} pokfruito){premium_text}")
