from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.db import migrations
from django.db.models.functions import Lower


REMOVED_USERNAMES = ("amandine", "mathieu", "dudu", "lola")
REMOVED_FAMILIES = ("barlet", "saint mleu")
NEW_USERNAMES = ("Vincent", "Catherine", "Victoire", "Edouard", "Charles", "Guigui", "Eleonore", "Manu")


def refresh_family_accounts(apps, schema_editor):
    database_alias = schema_editor.connection.alias
    user_model = apps.get_model(settings.AUTH_USER_MODEL)
    family_model = apps.get_model("core", "Family")
    profile_model = apps.get_model("core", "UserProfile")
    users = user_model.objects.using(database_alias).alias(normalized_username=Lower("username"))
    families = family_model.objects.using(database_alias).alias(normalized_name=Lower("name"))
    profiles = profile_model.objects.using(database_alias)

    users.filter(normalized_username__in=REMOVED_USERNAMES).delete()

    families_to_remove = families.filter(normalized_name__in=REMOVED_FAMILIES)
    profiles.filter(family__in=families_to_remove).update(family=None)
    families_to_remove.delete()

    for username in NEW_USERNAMES:
        if not users.filter(normalized_username=username.lower()).exists():
            user = users.create(username=username, password=make_password(username))
            # The live User post-save signal does not run for historical models.
            profiles.get_or_create(user_id=user.pk)


class Migration(migrations.Migration):
    # Include the historical relations Django needs to cascade account deletions.
    dependencies = [
        ("core", "0003_alter_userprofile_family"),
        ("admin", "0003_logentry_add_action_flag_choices"),
        ("albion_online", "0032_dailycraftdraft"),
        ("auth", "0012_alter_user_first_name_max_length"),
        ("baby_name", "0005_alter_evaluation_name"),
        ("finance_simulator", "0001_initial"),
        ("flash_cards", "0007_questionresult"),
        ("righteous_mind", "0002_resultrating_and_more"),
        ("watchlist", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(refresh_family_accounts),
    ]
