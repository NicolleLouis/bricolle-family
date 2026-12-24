import logging
import re
from datetime import timedelta
from decimal import Decimal, InvalidOperation

import requests
from django.utils import timezone

from poe2.models import MarketSnapshot

logger = logging.getLogger(__name__)


class GuidePrices:
    league = "Conquerors of Wraeclast"
    endpoint = "https://poe.ninja/poe2/api/economy/exchange/current/overview"
    stash_endpoint = "https://poe.ninja/poe2/api/economy/stash/current/item/overview"
    units = ("chaos", "exalted", "divine")
    marker = re.compile(
        r"\[\[(?:(Currency|Essences|Fragments|Expedition):)?([^|:\[\]\n]+)"
        r"(?:\|([1-9][0-9]{0,8}))?(?:\|(chaos|exalted|divine))?\]\]"
    )

    def __init__(self):
        self.markets = {}

    def render(self, text):
        return self.marker.sub(self._quote, text)

    def market(self, category):
        if category not in self.markets:
            self.markets[category] = self._load(category)
        return self.markets[category]

    def _quote(self, match):
        category, name, quantity, unit = match.groups()
        prices, stale = self.market(category or "Currency")
        name = name.strip()
        label = f"{quantity} × {name}" if quantity else name
        values = prices.get(name.casefold())
        if not values:
            return f"{label} (price unavailable)"
        amounts = []
        for currency in (unit,) if unit else self.units:
            total = Decimal(values[currency]) * int(quantity or 1)
            amount = f"{total:.8f}".rstrip("0").rstrip(".")
            amounts.append(f"{amount if amount != '0' else '<0.00000001'} {currency.title()} Orb")
        suffix = " · stale price" if stale else ""
        return f"{label} (≈ {' / '.join(amounts)}{suffix})"

    def _load(self, category):
        market = f"{self.league}:{category}"
        if category.startswith("Unique"):
            market += ":variants"
        if category == "UniqueJewels":
            market += ":adorned"
        snapshot = MarketSnapshot.objects.filter(pk=market).first()
        if snapshot and snapshot.fetched_at > timezone.now() - timedelta(hours=1):
            return snapshot.prices, False
        try:
            use_stash = category == "PrecursorTablets" or category.startswith("Unique")
            response = requests.get(
                self.stash_endpoint if use_stash else self.endpoint,
                params={"league": self.league, "type": category}, timeout=4
            )
            response.raise_for_status()
            prices = self._convert(response.json(), category)
        except (requests.RequestException, ValueError, KeyError, TypeError, InvalidOperation):
            logger.warning("No poe.ninja prices for %s", market, exc_info=True)
            return (snapshot.prices if snapshot else {}), True
        MarketSnapshot.objects.update_or_create(pk=market, defaults={"prices": prices})
        return prices, False

    def _convert(self, data, category):
        core = data["core"]
        rates = {**core["rates"], core["primary"]: 1}
        rates = {unit: self._positive(rates[unit]) for unit in self.units}
        if category.startswith("Unique"):
            names = {}
            for line in data["lines"]:
                if line.get("corrupted") and line["name"] not in ("From Nothing", "The Adorned"):
                    continue
                name = line["name"].casefold()
                if (line.get("baseType") or "").startswith("Runemastered "):
                    name = f"runemastered {name}"
                names[line["id"]] = name
        elif category == "PrecursorTablets":
            names = {
                line["id"]: f'{line["name"]}, {line["variant"]}'.casefold()
                for line in data["lines"] if line.get("variant")
            }
        else:
            names = {item["id"]: item["name"].casefold() for item in data["items"]}
        values = {
            names[line["id"]]: self._positive(line["primaryValue"])
            for line in data["lines"]
            if line["id"] in names and line["primaryValue"]
        }
        if not values:
            raise ValueError("Empty market")
        for unit, rate in rates.items():
            values[f"{unit} orb"] = Decimal(1) / rate
        return {
            name: {unit: str(value * rate) for unit, rate in rates.items()}
            for name, value in values.items()
        }

    @staticmethod
    def _positive(value):
        number = Decimal(str(value))
        if not number.is_finite() or number <= 0:
            raise ValueError("Invalid market value")
        return number
