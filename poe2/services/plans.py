from poe2.models import Plan


class PersonalPlans:
    @staticmethod
    def delete_completed(owner, selected_ids):
        Plan.objects.filter(owner=owner, completed=True, pk__in=selected_ids).delete()
