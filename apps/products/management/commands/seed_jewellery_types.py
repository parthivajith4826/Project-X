from django.core.management.base import BaseCommand
from apps.products.models import JewelleryType

class Command(BaseCommand):
    help = 'Seed default jewellery types'
    
    def handle(self, *args, **options):
        self.stdout.write('Seeding jewellery types...')
        
        types = [
            {'name': 'Ring', 'code': 'RG', 'display_order': 1},
            {'name': 'Earring', 'code': 'ER', 'display_order': 2},
            {'name': 'Necklace', 'code': 'NK', 'display_order': 3},
            {'name': 'Bracelet', 'code': 'BR', 'display_order': 4},
            {'name': 'Bangle', 'code': 'BG', 'display_order': 5},
            {'name': 'Chain', 'code': 'CH', 'display_order': 6},
            {'name': 'Pendant', 'code': 'PD', 'display_order': 7},
            {'name': 'Nose Pin', 'code': 'NP', 'display_order': 8},
            {'name': 'Toe Ring', 'code': 'TR', 'display_order': 9},
            {'name': 'Anklet', 'code': 'AK', 'display_order': 10},
        ]
        
        for type_data in types:
            obj, created = JewelleryType.objects.get_or_create(
                code=type_data['code'],
                defaults={
                    'name': type_data['name'],
                    'display_order': type_data['display_order'],
                    'is_active': True
                }
            )
            if created:
                self.stdout.write(f"  Created: {obj.name}")
            else:
                self.stdout.write(f"  Already exists: {obj.name}")
        
        self.stdout.write(self.style.SUCCESS('✅ Successfully seeded jewellery types!'))