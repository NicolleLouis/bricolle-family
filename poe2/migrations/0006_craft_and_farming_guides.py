from django.db import migrations


def add_references(apps, schema_editor):
    references = apps.get_model("poe2", "Reference").objects.using(schema_editor.connection.alias)
    references.get_or_create(
        url="https://guides-factory.com/games/path-of-exile-2/craft",
        defaults={
            "title": "Guides Factory",
            "category": "general",
            "description": "Consulter les guides de craft pour Path of Exile 2.",
        },
    )
    references.get_or_create(
        url="https://maxroll.gg/poe2/currency",
        defaults={
            "title": "Maxroll",
            "category": "general",
            "description": "Découvrir des stratégies de farm pour gagner des devises dans Path of Exile 2.",
        },
    )


class Migration(migrations.Migration):
    dependencies = [("poe2", "0005_farm_of_exile")]
    operations = [migrations.RunPython(add_references, migrations.RunPython.noop)]
