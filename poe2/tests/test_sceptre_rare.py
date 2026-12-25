import pytest

from poe2.services.prices import GuidePrices

pytestmark = pytest.mark.django_db
PATH = "/poe2/craft/chronal-sceptre/"


@pytest.fixture
def markets(monkeypatch):
    quotes = {
        "Currency": {"Perfect Regal Orb": 10, "Greater Exalted Orb": 4, "Exalted Orb": 1, "Perfect Exalted Orb": 20},
        "Ritual": {"Omen of Greater Exaltation": 2, "Omen of Dextral Crystallisation": 7},
        "Essences": {"Perfect Essence of Command": 5, "Greater Essence of Command": 3},
        "Abyss": {"Ancient Jawbone": 12, "Preserved Jawbone": 6},
    }

    def market(self, category):
        return {key.casefold(): {"chaos": str(value)} for key, value in quotes[category].items()}, False

    monkeypatch.setattr(GuidePrices, "market", market)
    return quotes


def test_perfect_route_includes_both_protection_options(admin_client, markets):
    page = admin_client.get(PATH + "?stage=perfect")
    assert page.status_code == 200
    assert b"Use the essence now" in page.content and b"Fill the last suffix first" in page.content
    assert b"?stage=greater" in page.content
    assert len(page.context["routes"]) == 10
    for route in page.context["routes"]:
        finish = route["finish"]
        price = markets["Currency"].get(finish) or markets["Abyss"][finish]
        common = 10 + 5 + price + (7 if route["protected"] else 0)
        assert route["separate"] == common + 8
        assert route["double"] == common + 6


def test_greater_route_replaces_regal_and_essence(admin_client, markets):
    markets["Ritual"]["Omen of Greater Exaltation"] = 8
    page = admin_client.get(PATH + "?stage=greater")
    assert "75–89%" in page.content.decode()
    assert b"Perfect Regal Orb" not in page.content
    assert page.context["subtotal"] == 3 + 8
    assert len(page.context["routes"]) == 5
    assert page.context["routes"][0]["separate"] == 3 + 8 + 1
    assert page.context["routes"][0]["double"] == 3 + 4 + 8 + 1


def test_missing_prices_only_disable_affected_totals(admin_client, markets):
    markets["Ritual"].clear()
    page = admin_client.get(PATH + "?stage=perfect")
    assert b"Unavailable" in page.content
    for route in page.context["routes"]:
        assert route["double"] is None
        assert (route["separate"] is None) == route["protected"]


@pytest.mark.parametrize("stage", ["perfect", "greater"])
def test_rare_material_icons_and_suffix_guidance(admin_client, markets, stage):
    from poe2.templatetags.poe2_prices import item_icon

    page = admin_client.get(PATH + "?stage=" + stage)
    html = page.content.decode()
    for name in page.context["costs"]:
        icon = item_icon(name, 24)
        assert icon and icon in html, name
    if stage == "perfect":
        assert "With three suffixes, skip the Dextral Omen" in html
        assert "Optional at 3 prefixes + 2 suffixes" in html
        assert page.context["subtotal"] == 10 + 5 + 4 + 2
    assert "Two separate rolls" not in html
    assert "Subtotal before base and finish" in html
    assert "Recommended recipe" not in html
