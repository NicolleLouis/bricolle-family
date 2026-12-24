from decimal import Decimal
from unittest.mock import Mock

import pytest

from poe2.services.price_input import PriceInput


def test_independent_prices_and_stale_exchange_rate():
    prices = Mock()
    prices.market.return_value = ({"divine orb": {"chaos": "125"}}, True)
    parameters = {"base": "2", "sale": "0.5", "sale_currency": "divine"}
    base = PriceInput(parameters, name="base", label="Base")
    sale = PriceInput(parameters, name="sale", label="Sale")
    assert base.in_chaos(prices) == (2, False)
    assert sale.in_chaos(prices) == (Decimal("62.5"), True)
    prices.market.assert_called_once_with("Currency")


@pytest.mark.django_db
def test_price_defaults_are_private_and_scoped(admin_user, django_user_model):
    options = dict(name="base", label="Base", guide="first", owner=admin_user)
    assert PriceInput({"base": "5", "base_currency": "divine"}, **options).save()
    other = django_user_model.objects.create_user(username="other")
    for change in ({"owner": other}, {"guide": "second"}, {"name": "sale"}):
        assert not PriceInput({}, **(options | change)).is_bound
    assert PriceInput({}, **options)["currency"].value() == "divine"
