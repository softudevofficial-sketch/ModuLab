from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('orders', '0006_remove_order_coupon'),
    ]

    operations = [
        migrations.RenameField(
            model_name='order',
            old_name='stripe_id',
            new_name='wompi_id',
        ),
        migrations.AddField(
            model_name='order',
            name='wompi_reference',
            field=models.CharField(blank=True, db_index=True, max_length=100, null=True),
        ),
    ]
