from decimal import Decimal

import pytest

from poe2.models import SirenscalePrices
from poe2.services.prices import GuidePrices

pytestmark = pytest.mark.django_db
PATH = "/poe2/craft/sirenscale-gloves/"


@pytest.fixture
def market(monkeypatch):
    quotes = {"orb of transmutation": {"chaos": "0.1"}, "orb of augmentation": {"chaos": "0.2"}}
    monkeypatch.setattr(GuidePrices, "market", lambda self, category: (quotes, False))


def test_guide_counts_both_orders(admin_client, market):
    assert PATH in admin_client.get("/poe2/craft/").content.decode()
    page = admin_client.get(PATH)
    rows = page.context["rows"]
    assert len(rows) == 9
    expected = 3000 / 136205 / 72505 + 1 / 136205 * 3000 / 63700
    assert float(rows[0]["critical"]) == pytest.approx(100 * expected)
    assert float(rows[0]["success"]) == pytest.approx(300100 * expected)
    assert float(rows[-1]["augment"]) == pytest.approx(600100 / 19401)
    assert page.context["best"] is None


def test_save_prices_and_include_t1_resistances(admin_client, admin_user, market):
    data = dict(item_level=82, base=1, resistance=10, critical=100, base_currency="chaos",
                resistance_currency="chaos", critical_currency="chaos")
    page = admin_client.post(PATH, data, follow=True)
    assert SirenscalePrices.objects.get(owner=admin_user).item_level == 82
    best = page.context["best"]
    assert best["resistance"] == best["critical"] * 6000
    assert float(best["cost"]) == pytest.approx(1.1 + 9001 / 140455 * 0.2)
    assert best["profit"] == pytest.approx(best["critical"] * Decimal(601) - best["cost"])
    invalid = admin_client.post(PATH, dict(data, item_level=79, base=-1))
    assert set(invalid.context["form"].errors) == {"item_level", "base"}
    for name in ("base", "resistance", "critical"):
        assert f'value="{data[name]}"' in str(page.context["form"][name])
    fractional = admin_client.post(PATH, dict(data, base="1.5", resistance="2.5", critical="3.5"))
    assert set(fractional.context["form"].errors) == {"base", "resistance", "critical"}
