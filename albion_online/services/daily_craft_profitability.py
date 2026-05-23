from decimal import Decimal, ROUND_CEILING


class DailyCraftProfitabilityService:
    PURCHASE_TAX_RATE = Decimal("0.02")
    LISTING_FEE_RATE = Decimal("0.045")
    SALES_TAX_RATE = Decimal("0.02")
    MINIMUM_MARGIN_RATE = Decimal("0.05")
    SALE_NET_FACTOR = Decimal("0.935")
    ENCHANTMENT_TIERS = range(5)

    def build_rows(self, recipe_payload: dict) -> list[dict]:
        resources = recipe_payload.get("resources") or []
        rrr_rate = self._normalize_rate(recipe_payload.get("rrr", 0))

        rows = []
        for tier in self.ENCHANTMENT_TIERS:
            resource_details = []
            total_effective_cost = Decimal("0")
            is_tier_available = bool(resources)

            for resource in resources:
                resource_detail = self._build_resource_detail(resource, tier, rrr_rate)
                resource_details.append(resource_detail)
                if resource_detail["price"] is None:
                    is_tier_available = False
                    continue

                total_effective_cost += resource_detail["effective_cost"]

            minimum_sale_price = None
            minimum_net_revenue = None
            if is_tier_available:
                minimum_net_revenue = total_effective_cost * (Decimal("1") + self.MINIMUM_MARGIN_RATE)
                minimum_sale_price = self._round_up_to_int(minimum_net_revenue / self.SALE_NET_FACTOR)

            rows.append(
                {
                    "tier": tier,
                    "is_available": is_tier_available,
                    "minimum_sale_price": minimum_sale_price,
                    "minimum_net_revenue": minimum_net_revenue,
                    "total_effective_cost": total_effective_cost if is_tier_available else None,
                    "resource_details": resource_details,
                    "rrr_rate": rrr_rate,
                    "purchase_tax_rate": self.PURCHASE_TAX_RATE,
                    "listing_fee_rate": self.LISTING_FEE_RATE,
                    "sales_tax_rate": self.SALES_TAX_RATE,
                }
            )
        return rows

    def _build_resource_detail(self, resource: dict, tier: int, rrr_rate: Decimal) -> dict:
        quantity = self._to_decimal(resource.get("quantity"))
        price = self._build_tier_price(resource, tier)

        if quantity is None or price is None:
            return {
                "tier": tier,
                "quantity": quantity,
                "price": price,
                "raw_cost": None,
                "purchase_tax_amount": None,
                "gross_purchase_cost": None,
                "resource_return_amount": None,
                "effective_cost": None,
            }

        raw_cost = quantity * price
        purchase_tax_amount = raw_cost * self.PURCHASE_TAX_RATE
        gross_purchase_cost = raw_cost + purchase_tax_amount
        resource_return_amount = gross_purchase_cost * rrr_rate
        effective_cost = gross_purchase_cost - resource_return_amount

        return {
            "tier": tier,
            "quantity": quantity,
            "price": price,
            "raw_cost": raw_cost,
            "purchase_tax_amount": purchase_tax_amount,
            "gross_purchase_cost": gross_purchase_cost,
            "resource_return_amount": resource_return_amount,
            "effective_cost": effective_cost,
        }

    def _build_tier_price(self, resource: dict, tier: int) -> Decimal | None:
        prices_by_enchantment = resource.get("prices_by_enchantment") or {}
        raw_price = (
            prices_by_enchantment.get(str(tier))
            if str(tier) in prices_by_enchantment
            else prices_by_enchantment.get(tier)
        )
        return self._to_decimal(raw_price)

    def _normalize_rate(self, value) -> Decimal:
        rate = self._to_decimal(value)
        if rate is None:
            return Decimal("0")
        if rate > 1:
            return rate / Decimal("100")
        return rate

    def _round_up_to_int(self, value: Decimal) -> int:
        return int(value.to_integral_value(rounding=ROUND_CEILING))

    def _to_decimal(self, value) -> Decimal | None:
        if value is None or value == "":
            return None
        if isinstance(value, Decimal):
            return value
        return Decimal(str(value))
