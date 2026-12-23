from django.db import migrations


def add_references(apps, schema_editor):
    references = apps.get_model("poe2", "Reference").objects.using(schema_editor.connection.alias)
    references.get_or_create(
        url="https://exile.codex-wiki.com/",
        defaults={
            "title": "Exile Codex",
            "category": "general",
            "description": "Browse Path of Exile 2 guides.",
        },
    )
    references.get_or_create(
        url="https://exile.codex-wiki.com/guides/poe2-1-0-how-im-farming-over-500k-gold-per-map-unstable/",
        defaults={
            "title": "Gold farming · Exile Codex",
            "category": "general",
            "description": "Explore a mapping strategy for farming Gold in Path of Exile 2.",
        },
    )


class Migration(migrations.Migration):
    dependencies = [("poe2", "0013_massivemittsprices_rare_currency_and_more")]
    operations = [migrations.RunPython(add_references, migrations.RunPython.noop)]
