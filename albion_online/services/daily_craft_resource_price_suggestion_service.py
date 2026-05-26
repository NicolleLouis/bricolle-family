from collections import defaultdict

from albion_online.constants.object_type import RESOURCE_TYPES
from albion_online.models import Object, Price


class DailyCraftResourcePriceSuggestionService:
    ENCHANTMENT_TIERS = range(5)
    TIER = 4
    QUALITY = 1

    def build_t4_price_suggestions_by_resource_type(self) -> dict[str, dict[str, int | None]]:
        resource_objects = list(
            Object.objects.filter(type__in=RESOURCE_TYPES, tier=self.TIER)
            .only("id", "type_id", "enchantment")
            .order_by("type_id", "enchantment", "aodp_id")
        )
        resource_objects_by_type = self._build_resource_objects_by_type(resource_objects)
        latest_price_by_object_id = self._build_latest_price_by_object_id(resource_objects)

        suggestions = {}
        for resource_type in sorted(RESOURCE_TYPES):
            suggestions[resource_type] = {
                str(tier): self._build_suggested_price(
                    resource_objects_by_type.get(resource_type, {}).get(tier),
                    latest_price_by_object_id,
                )
                for tier in self.ENCHANTMENT_TIERS
            }
        return suggestions

    def _build_resource_objects_by_type(self, resource_objects: list[Object]) -> dict[str, dict[int, Object]]:
        resource_objects_by_type = defaultdict(dict)
        for resource_object in resource_objects:
            resource_objects_by_type[resource_object.type_id][resource_object.enchantment] = resource_object
        return resource_objects_by_type

    def _build_latest_price_by_object_id(self, resource_objects: list[Object]) -> dict[int, int]:
        object_ids = [resource_object.id for resource_object in resource_objects]
        if not object_ids:
            return {}

        latest_price_by_object_id = {}
        for price in (
            Price.objects.filter(object_id__in=object_ids, quality=self.QUALITY)
            .only("id", "object_id", "sell_price_min", "sell_price_min_date")
            .order_by("object_id", "-sell_price_min_date", "-id")
        ):
            latest_price_by_object_id.setdefault(price.object_id, price.sell_price_min)
        return latest_price_by_object_id

    def _build_suggested_price(self, resource_object: Object | None, latest_price_by_object_id: dict[int, int]) -> int | None:
        if resource_object is None:
            return None
        return latest_price_by_object_id.get(resource_object.id)
