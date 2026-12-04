from django.core.management.base import BaseCommand
from django.db import transaction

from api.validators import mask_phone, normalize_az_phone
from apps.stores.models import Store

PHONE_FIELDS = ('whatsapp_number', 'phone')


class Command(BaseCommand):
    help = (
        "Normalise store WhatsApp/phone numbers to 994XXXXXXXXX. "
        "Dry run by default; pass --apply to write changes. "
        "Invalid numbers are reported and never modified."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--apply',
            action='store_true',
            help='Write the normalised values to the database (default: dry run).',
        )

    def handle(self, *args, **options):
        apply_changes = options['apply']
        mode = 'APPLY' if apply_changes else 'DRY RUN'
        self.stdout.write(f'normalize_store_phones [{mode}]')

        changed = unchanged = invalid = 0
        updates = []

        for store in Store.objects.order_by('id').only('id', *PHONE_FIELDS):
            store_updates = {}
            for field in PHONE_FIELDS:
                old = getattr(store, field) or ''
                if not old.strip():
                    continue
                new = normalize_az_phone(old)
                if new is None:
                    invalid += 1
                    self.stdout.write(f'store={store.id} {field}: {mask_phone(old)} -> INVALID')
                elif new == old:
                    unchanged += 1
                else:
                    changed += 1
                    store_updates[field] = new
                    self.stdout.write(f'store={store.id} {field}: {mask_phone(old)} -> {mask_phone(new)}')
            if store_updates:
                updates.append((store.id, store_updates))

        if apply_changes and updates:
            with transaction.atomic():
                for store_id, fields in updates:
                    # .update() avoids touching unrelated fields and save() side effects.
                    Store.objects.filter(pk=store_id).update(**fields)

        summary = f'{changed} to change, {unchanged} already normalised, {invalid} invalid.'
        if apply_changes:
            self.stdout.write(self.style.SUCCESS(f'Applied. {summary}'))
        else:
            self.stdout.write(f'Dry run, nothing written. {summary} Re-run with --apply to write.')
