from django.db import migrations


def revoke(apps, schema_editor):
    """Invitation-only onboarding is replaced by public applications:
    revoke every invitation that is still open. Idempotent."""
    StoreInvitation = apps.get_model('stores', 'StoreInvitation')
    StoreInvitation.objects.filter(is_revoked=False).update(is_revoked=True)


class Migration(migrations.Migration):

    dependencies = [
        ('stores', '0006_storeapplication'),
    ]

    operations = [
        migrations.RunPython(revoke, migrations.RunPython.noop),
    ]
