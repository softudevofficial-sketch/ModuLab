from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('shop', '0016_homebanner'),
    ]

    operations = [
        migrations.RunSQL(
            sql='DROP TABLE IF EXISTS wishlist_userwishlist',
        ),
    ]
