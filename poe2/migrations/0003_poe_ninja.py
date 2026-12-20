from django.db import migrations


def add_reference(apps, schema_editor):
    reference = apps.get_model("poe2", "Reference")
    reference.objects.using(schema_editor.connection.alias).get_or_create(
        url="https://poe.ninja/poe2/economy/conquerorsofwraeclast/currency",
        defaults={
            "title": "poe.ninja",
            "category": "general",
            "description": "Estimer le coût des ressources et comparer la rentabilité des crafts et des stratégies de farm.",
        },
    )


class Migration(migrations.Migration):
    dependencies = [("poe2", "0002_market_prices")]
    operations = [migrations.RunPython(add_reference, migrations.RunPython.noop)]
