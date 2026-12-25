import base64
import gzip
import json

import pytest

from poe2.models import SavedGuidePrice
from poe2.services.prices import GuidePrices
from poe2.services.sceptre_odds import SceptreOdds


PATH = "/poe2/craft/chronal-sceptre/?stage=greater"


def decode(link):
    return json.loads(gzip.decompress(base64.urlsafe_b64decode(link.split("/")[-1] + "==")))


@pytest.fixture
def market(monkeypatch):
    values = {name.casefold(): {"chaos": "1"} for name in SceptreOdds.finishes}
    values.update({"greater essence of command": {"chaos": "2"}, "divine orb": {"chaos": "10"}})
    monkeypatch.setattr(GuidePrices, "market", lambda self, category: (values, False))


@pytest.mark.parametrize("pure,count", [(True, 18), (False, 45)])
def test_disjoint_outcomes(pure, count):
    distributions = SceptreOdds.distributions(pure)
    assert len(distributions) == 5
    for distribution in distributions.values():
        assert sum(distribution.values()) == pytest.approx(1)
        assert len(distribution) == count
        for (first, second, strong, other), probability in distribution.items():
            assert 1 <= first + second <= 2
            assert 1 <= strong + other <= 3
            assert not pure or (first and strong)
            assert probability > 0
    def average_hits(finish):
        return sum(sum(bucket) * chance for bucket, chance in distributions[finish].items())
    assert average_hits("Perfect Exalted Orb") > average_hits("Greater Exalted Orb") > average_hits("Exalted Orb")


@pytest.mark.django_db
def test_cumulative_minima_and_base_filters(admin_client, market):
    page = admin_client.get(PATH + "&finish=Ancient%20Jawbone")
    assert page.context["selected"] == {}
    assert b"formaction=" not in page.content
    assert any(row["odds"][0][0] < row["odds"][0][1] for row in page.context["outcomes"])
    recovery, pure = page.context["comparisons"][:2]
    assert 0 < recovery["three_first"] < pure["three_first"] < 100
    bases = [decode(entry["url"]) for entry in page.context["base_inputs"]]
    for base in bases:
        assert base["filters"]["type_filters"]["filters"]["rarity"]["option"] == "magic"
    for row in page.context["outcomes"]:
        query = decode(row["url"])
        assert query["filters"]["type_filters"]["filters"]["rarity"]["option"] == "rare"
        first, second, strong, other = row["counts"]
        groups = query["stats"]
        assert groups[2]["filters"][0]["value"] == {"min": 75}
        counts = [group for group in groups if group["type"] == "count"]
        assert [group["value"]["min"] for group in counts] == [first, strong, first + second, strong + other]
        assert [group["filters"] for group in counts] == [
            group["filters"] for base in reversed(bases) for group in base["stats"]
        ]
        assert [entry["value"]["min"] for entry in counts[0]["filters"]] == [61, 4, 32, 32, 26, 21]
        assert [entry["value"]["min"] for entry in counts[1]["filters"]] == [17, 35, 35, 66, 14, 46]


@pytest.mark.django_db
def test_partial_complete_and_invalid_prices(admin_client, market):
    data = {"recovery": "1", "recovery_currency": "chaos", "pure": "2", "pure_currency": "chaos",
            "sale_2030": "0", "sale_2030_currency": "chaos"}
    page = admin_client.post(PATH, data, follow=True)
    assert b"Recommended recipe" not in page.content
    assert page.context["best_route"] is None
    assert 0 < page.context["comparisons"][0]["coverage"] < 100
    for row in page.context["outcomes"]:
        name = row["amount"].name
        data[name] = "2"
        data[name + "_currency"] = "divine"
    page = admin_client.post(PATH, data, follow=True)
    assert b"Recommended recipe" in page.content
    assert b"Total batch cost" in page.content
    assert b"6.000 chaos" in page.content
    assert page.context["best_route"]["batch"]["size"] == 1
    assert page.context["best_route"]["batch"]["cost"] == 6
    assert page.context["best_route"]["base"].startswith("Recovery")
    for row in page.context["comparisons"]:
        assert row["complete"]
        assert float(row["revenue"]) == pytest.approx(20)
        assert float(row["profit"]) == pytest.approx(14 if row["base"].startswith("Recovery") else 13)
        assert float(row["win"]) == pytest.approx(100)
    assert page.context["selected"]["pure"]["finish"] == "Exalted Orb"
    data["sale_2030"] = "1000"
    updated = admin_client.post(PATH + "&finish=Exalted%20Orb", data, follow=True)
    for index, base in enumerate(("recovery", "pure")):
        selected = updated.context["selected"][base]
        assert selected["finish"] == "Ancient Jawbone"
        odds = SceptreOdds.distributions(base == "pure")[selected["finish"]]
        for row in updated.context["outcomes"]:
            chance = odds.get(row["counts"], 0) * 100
            assert row["odds"][index] == (chance, chance)
    invalid = admin_client.post(PATH, dict(data, pure="-1", recovery="42"))
    assert invalid.context["base_inputs"][1]["amount"].errors
    assert SavedGuidePrice.objects.get(guide="chronal-sceptre-greater", name="recovery").amount == 1


def test_jawbones_take_best_of_three_on_the_open_side():
    from poe2.services.sceptre_odds import PREFIX_POOL, SUFFIX_POOL

    blocked = frozenset([*PREFIX_POOL[:2], *SUFFIX_POOL[:2]])
    for finish, floor in (("Preserved Jawbone", 0), ("Ancient Jawbone", 2)):
        single = dict(SceptreOdds._last_roll(blocked, floor, 1))
        best = dict(SceptreOdds._last_roll(blocked, *SceptreOdds.finishes[finish]))
        assert best[None] == pytest.approx(single[None] ** 3)
        assert best[2] == pytest.approx(1 - (1 - single[2]) ** 3)
        assert sum(best.values()) == pytest.approx(1)


@pytest.mark.django_db
def test_base_and_sale_prices_display_whole_numbers_without_changing_saved_precision(admin_client, market):
    from decimal import Decimal

    data = {"sale_2030": "500", "sale_2021": "8.5", "pure": "2.75", "recovery": "1.25"}
    data.update({name + "_currency": "divine" for name in list(data)})
    page = admin_client.post(PATH, data, follow=True)
    assert b'name="sale_2030" value="500"' in page.content
    assert b'name="sale_2021" value="9"' in page.content
    assert b'name="pure" value="3"' in page.content
    assert b'name="recovery" value="1"' in page.content
    admin_client.post(PATH, dict(data, sale_2021="9", pure="3", recovery="1"))
    assert SavedGuidePrice.objects.get(name="pure").amount == Decimal("2.75")
    assert SavedGuidePrice.objects.get(name="recovery").amount == Decimal("1.25")
    assert SavedGuidePrice.objects.get(name="sale_2021").amount == Decimal("8.5")


def test_batch_requires_strict_profit_across_all_crafts():
    from decimal import Decimal
    from poe2.services.sceptre_outcomes import SceptreOutcomes

    # One sale exactly covers two crafts. The first profitable 75% batch requires three crafts.
    sales = [(Decimal("0.7"), Decimal(2)), (Decimal("0.3"), Decimal(0))]
    route = SceptreOutcomes._estimate(sales, Decimal("0.5"), Decimal("0.5"))
    batch = SceptreOutcomes._batch(route)
    assert batch["size"] == 3
    assert batch["cost"] == 3
    assert batch["profit"] == Decimal("1.2")
    assert batch["probability"] == Decimal("78.4")


@pytest.mark.django_db
def test_clear_sale_prices_is_scoped_to_owner_and_guide(admin_client, admin_user, django_user_model, market):
    guide = "chronal-sceptre-greater"
    other = django_user_model.objects.create_user(username="other-crafter")
    for owner, slug, name in (
        (admin_user, guide, "pure"), (admin_user, guide, "recovery"),
        (other, guide, "sale_2030"), (admin_user, "another-guide", "sale_2030"),
    ):
        SavedGuidePrice.objects.create(owner=owner, guide=slug, name=name, amount=4, currency="chaos")
    for counts in SceptreOdds.distributions(False)["Exalted Orb"]:
        SavedGuidePrice.objects.create(owner=admin_user, guide=guide, name="sale_" + "".join(map(str, counts)),
                                       amount=0, currency="divine")
    page = admin_client.get(PATH + "&action=clear_sales")
    assert page.context["saved_sales"] == 45
    assert b"Clear saved sale prices" in page.content
    page = admin_client.post(PATH, {"action": "clear_sales"}, follow=True)
    assert page.context["saved_sales"] == 0
    assert page.context["best_route"] is None
    assert all(row["amount"].initial is None for row in page.context["outcomes"])
    assert SavedGuidePrice.objects.filter(amount=4).count() == 4
