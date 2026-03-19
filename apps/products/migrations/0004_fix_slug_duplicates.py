from django.db import migrations
from django.utils.text import slugify

def fix_slugs(apps, schema_editor):
    JewelleryDesign = apps.get_model('products', 'JewelleryDesign')
    
    # Fix all existing designs
    for design in JewelleryDesign.objects.all():
        # Generate a unique slug based on name + id
        if design.name:
            base_slug = slugify(design.name)[:50]
        else:
            base_slug = f"design-{design.id}"
        
        # Make it unique by appending id
        design.slug = f"{base_slug}-{design.id}"
        design.save()
        print(f"Fixed: {design.id} -> {design.slug}")

class Migration(migrations.Migration):
    dependencies = [
        ('products', '0002_jewellerydesign_fixed_price_and_more'),  # ← Changed to depend on 0002, not 0003
    ]

    operations = [
        migrations.RunPython(fix_slugs),
    ]