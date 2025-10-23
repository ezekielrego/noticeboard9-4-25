from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('noticeapp', '0002_appconfig_listing_manual_likes_noticeuser_photo_url_and_more'),
    ]

    operations = [
        migrations.AlterField(
            model_name='premiumlisting',
            name='wp_listing_id',
            field=models.PositiveBigIntegerField(unique=True, null=True, blank=True),
        ),
    ]


