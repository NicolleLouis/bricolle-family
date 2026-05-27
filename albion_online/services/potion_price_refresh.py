from albion_online.constants.potion import POTION_RECIPE_DEFINITION
from albion_online.models import Object, Price
from albion_online.services.market_price_refresh_core import GroupedPriceRefreshCore
from albion_online.services.price_fetcher import AlbionOnlineDataPriceFetcher


class PotionPriceRefreshService(GroupedPriceRefreshCore):
    request_log_source = "potion"

    def __init__(self, fetcher=None):
        super().__init__(fetcher or AlbionOnlineDataPriceFetcher())

    def refresh_prices(self) -> list[Price]:
        price_groups = [self._get_output_objects(), self._get_input_objects()]
        return self.refresh_prices_from_groups(price_groups)

    def _get_output_objects(self):
        return Object.objects.filter(
            **POTION_RECIPE_DEFINITION["config"]["output_filter"],
        ).order_by("aodp_id")

    def _get_input_objects(self):
        input_filters = [recipe_input["object_filter"] for recipe_input in POTION_RECIPE_DEFINITION["config"]["inputs"]]
        query = Object.objects.none()
        for input_filter in input_filters:
            query = query | Object.objects.filter(**input_filter)
        return query.distinct().order_by("aodp_id")

