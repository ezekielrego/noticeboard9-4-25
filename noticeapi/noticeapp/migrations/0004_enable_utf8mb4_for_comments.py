from django.db import migrations, connection


def enable_utf8mb4_for_comments(apps, schema_editor):
    # Only run on MySQL; SQLite/others don't need this or support it
    if connection.vendor != 'mysql':
        return
    with connection.cursor() as cursor:
        # Ensure table exists before altering
        cursor.execute("""
            SELECT COUNT(*) FROM information_schema.tables
            WHERE table_schema = DATABASE() AND table_name = 'comments'
        """)
        exists = cursor.fetchone()[0] > 0
        if not exists:
            return
        # Convert table default to utf8mb4
        cursor.execute("ALTER TABLE `comments` CONVERT TO CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        # Ensure the text column uses utf8mb4 explicitly
        try:
            cursor.execute("ALTER TABLE `comments` MODIFY `text` LONGTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        except Exception:
            # Some MySQL variants may map TextField to TEXT; try that variant
            try:
                cursor.execute("ALTER TABLE `comments` MODIFY `text` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            except Exception:
                pass


def noop(apps, schema_editor):
    # Safe no-op on reverse
    return


class Migration(migrations.Migration):

    dependencies = [
        ('noticeapp', '0003_alter_premiumlisting_wp_listing_id_nullable'),
    ]

    operations = [
        migrations.RunPython(enable_utf8mb4_for_comments, noop),
    ]


