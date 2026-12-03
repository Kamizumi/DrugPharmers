from django.core.management.base import BaseCommand
from django.conf import settings
import csv
from drugs.models import Drug
class Command(BaseCommand):

    help = "Seeds the database with our initial 200 drugs (missing 100)"

    def handle(self, *args, **options):

        self.stdout.write(self.style.WARNING(f"\nSeeding data"))

        with open(settings.DRUG_SEED_CSV, encoding = 'utf-8-sig') as drug_file:
            reader = csv.DictReader(drug_file)
            for row in reader:

                Drug.objects.update_or_create(
                    generic_name = row['generic_name'],
                    brand_name = row['brand_name'],
                    defaults = {
                        'ranking' : int(row['rank']),
                        'drug_class': row['drug_class'],
                        'pharm_class' : row['pharm_class'],
                        'therapeutic_category' : row['therapeutic_category'],
                        'primary_fda_ind': row['primary_fda_ind'],
                        'other_fda_ind': row['other_fda_ind'],
                        'avail_strengths': row['available_strengths'],
                        'moa': row['moa'],
                        'dosing_regimen': row['dosing_regimen'],
                        'side_effects': row['side_effects'],
                        'boxed_warnings': row['boxed_warnings']

                    }
                )
        self.stdout.write(self.style.WARNING(f"\nSucessfully seeded data"))


    

