from django.db import migrations


def add_reference(apps, schema_editor):
    reference = apps.get_model("poe2", "Reference")
    reference.objects.using(schema_editor.connection.alias).get_or_create(
        url="https://farmofexile.com/poe2",
        defaults={
            "title": "Farm of Exile",
            "category": "general",
            "description": "Explorer les stratégies de farm dans Path of Exile 2.",
        },
    )


class Migration(migrations.Migration):
    dependencies = [("poe2", "0004_template_guides")]
    operations = [migrations.RunPython(add_reference, migrations.RunPython.noop)]
