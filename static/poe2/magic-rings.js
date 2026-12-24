"use strict";

class RingCalculator {
    static strategies(pools, rates, purchase, life, noLife) {
        return pools.flatMap((first, transmutation) => pools.map((second, augmentation) => {
            const transmutationPrice = rates[2 + transmutation];
            const start = purchase + transmutationPrice;
            const extra = rates[5 + augmentation];
            const advance = first.prefix + first.suffix;
            const success = first.prefix * second.addSuffix + first.suffix * second.addPrefix;
            const cost = start + advance * extra;
            const lifeChance = first.prefix * first.lifeShare * second.addSuffix
                + first.suffix * second.addPrefix * second.lifeShare;
            const distribution = [
                {label: "Life", price: life, chance: lifeChance},
                {label: "No Life", price: noLife, chance: success - lifeChance},
            ];
            let revenue = 0;
            let gain = 0;
            for (const outcome of distribution) {
                revenue += outcome.chance * outcome.price;
                if (outcome.price > start + extra) gain += outcome.chance;
            }
            const profit = revenue - cost;
            if (!Number.isFinite(profit)) gain = NaN;
            return {
                transmutation, augmentation, purchase, transmutationPrice, start, extra,
                advance, success, cost, profit, gain, distribution, revenue,
            };
        }));
    }

    // Build relative binomial weights from the mode to avoid underflow for large lots.
    static binomial(count, probability) {
        const mode = Math.min(count, Math.floor((count + 1) * probability));
        const weights = [1];
        let first = mode;
        let total = 1;
        let weight = 1;
        while (first > 0 && weight > 1e-16) {
            weight *= first * (1 - probability) / ((count - first + 1) * probability);
            weights.push(weight);
            total += weight;
            first--;
        }
        weights.reverse();
        weight = 1;
        for (let index = mode; index < count && weight > 1e-16; index++) {
            weight *= (count - index) * probability / ((index + 1) * (1 - probability));
            weights.push(weight);
            total += weight;
        }
        return {first, weights: weights.map(value => value / total)};
    }

    static profitChance(strategy, count) {
        const {start, extra, success, advance, distribution} = strategy;
        const [low, high] = [...distribution].sort((left, right) => left.price - right.price);
        if (high.price <= start + extra || !success) return 0;
        if (count > 100000) return RingCalculator.normalProfitChance(strategy, count);

        // Given the number of hits, the split of their prices is independent of
        // how many misses consumed an augmentation. Each hit always consumed one.
        const hits = RingCalculator.binomial(count, success);
        const failureRate = success === 1 ? 0 : (advance - success) / (1 - success);
        let chance = 0;
        hits.weights.forEach((probability, index) => {
            const sold = hits.first + index;
            const minimumCost = count * start + sold * extra;
            if (sold * high.price <= minimumCost) return;
            if (sold * low.price > count * (start + extra) * (1 + 1e-14)) {
                chance += probability;
                return;
            }
            const expensive = RingCalculator.binomial(sold, high.chance / success);
            const misses = RingCalculator.binomial(count - sold, failureRate);
            let accepted = 0;
            let cumulative = 0;
            // Increasing revenue can only increase the number of affordable misses.
            expensive.weights.forEach((share, offset) => {
                const premium = expensive.first + offset;
                const revenue = premium * high.price + (sold - premium) * low.price;
                while (accepted < misses.weights.length) {
                    const cost = minimumCost + (misses.first + accepted) * extra;
                    if (revenue <= cost * (1 + 1e-14)) break;
                    cumulative += misses.weights[accepted++];
                }
                chance += probability * share * cumulative;
            });
        });
        return Math.min(1, chance);
    }

    static normalProfitChance(strategy, count) {
        const {start, extra, advance, success, distribution, profit} = strategy;
        const variance = (1 - advance) * (start + profit) ** 2
            + (advance - success) * (start + extra + profit) ** 2
            + distribution.reduce((sum, outcome) =>
                sum + outcome.chance * (outcome.price - start - extra - profit) ** 2, 0);
        if (!variance) return profit > 0 ? 1 : 0;
        // Standard normal CDF via the Abramowitz and Stegun 26.2.17 polynomial.
        const score = Math.abs(profit) * Math.sqrt(count / variance);
        const t = 1 / (1 + 0.2316419 * score);
        const tail = Math.exp(-score * score / 2) / Math.sqrt(2 * Math.PI) * t
            * (0.319381530 + t * (-0.356563782 + t * (1.781477937 + t * (-1.821255978 + t * 1.330274429))));
        return profit >= 0 ? 1 - tail : tail;
    }

    static returnOnCost({profit, cost}) {
        return cost > 0 ? profit / cost : NaN;
    }

    static profitLabel(profit, exaltRate) {
        const useExalt = Math.abs(profit) < 1 && Number.isFinite(exaltRate) && exaltRate > 0;
        const amount = useExalt ? profit / exaltRate : profit;
        return amount.toLocaleString("en-GB", {maximumFractionDigits: 4}) + (useExalt ? " Exalted Orbs" : " chaos");
    }

    static batch(strategy, count) {
        return {
            augmentations: count * strategy.advance,
            cost: count * strategy.cost,
            profit: count * strategy.profit,
            returnOnCost: RingCalculator.returnOnCost(strategy),
            sales: count * strategy.success,
            profitChance: RingCalculator.profitChance(strategy, count),
        };
    }
}

function initializeRingGuide() {
    const element = id => document.getElementById(id);
    const levels = JSON.parse(element("ring-levels").textContent);
    const names = JSON.parse(element("ring-qualities").textContent);
    const key = "poe2:conquerors:magic-rings:" + document.currentScript.dataset.owner;
    const cards = [...document.querySelectorAll(".base")];
    const fields = [...document.querySelectorAll("article input, article select")];
    const format = value => Number.isFinite(value)
        ? value.toLocaleString("en-GB", {maximumFractionDigits: 4}) : "—";
    const percent = value => Number.isFinite(value) ? format(100 * value) + " %" : "—";
    const tone = profit => profit > 0 ? "text-success" : "text-danger";
    const pair = strategy => names[strategy.transmutation] + " → " + names[strategy.augmentation];
    const rates = JSON.parse(element("ring-rates").textContent).map(value =>
        Number(value) > 0 ? Number(value) : NaN);
    const missing = rates.slice(2).some(Number.isNaN)
        ? "Orb price unavailable on poe.ninja."
        : "Enter purchase and sale prices or use chaos if the exchange rate is unavailable.";
    const rows = values => values.map(cells =>
        "<tr>" + cells.map(cell => "<td>" + cell + "</td>").join("") + "</tr>").join("");

    names.forEach((first, index) => names.forEach((second, offset) =>
        element("pair").add(new Option(first + " → " + second, index * 3 + offset))));

    function renderBatch(strategy) {
        const size = element("size").valueAsNumber;
        const batches = element("batches").valueAsNumber;
        const count = size * batches;
        if (![size, batches].every(value => Number.isInteger(value) && value >= 1 && value <= 100000)) {
            return "Enter two whole numbers from 1 to 100,000.";
        }
        if (!strategy || !Number.isFinite(strategy.profit)) return missing;
        const result = RingCalculator.batch(strategy, count);
        const perBatch = batches === 1 ? result.profitChance : RingCalculator.profitChance(strategy, size);
        const combined = batches === 1 ? "" :
            ` · Across all ${format(batches)} batches <strong>${percent(result.profitChance)}</strong>`;
        const note = count > 100000 ? " Totals above 100,000 bases use a normal approximation." : "";
        const items = [
            ["Normal bases", count, strategy.purchase, "base-icons-" + element("tier").value],
            ["Transmutations · " + names[strategy.transmutation], count, strategy.transmutationPrice, "transmutation-icon"],
            ["Augmentations · " + names[strategy.augmentation] + " (average)", result.augmentations, strategy.extra, "augmentation-icon"],
        ];
        return `<h2 class="h5">Shopping list · ${element("tier").selectedOptions[0].text}</h2>
            <div class="table-responsive">
                <table class="table table-sm text-end text-nowrap mb-2">
                    <thead><tr><th class="text-start">Item</th><th>Quantity</th>
                        <th>Unit price (chaos)</th><th>Subtotal (chaos)</th></tr></thead>
                    <tbody>${items.map(([label, quantity, price, icon]) => `<tr>
                        <th scope="row" class="text-start fw-normal">${element(icon).innerHTML} ${label}</th>
                        <td>${format(quantity)}</td><td>${format(price)}</td>
                        <td>${format(quantity * price)}</td></tr>`).join("")}</tbody>
                    <tfoot><tr><th colspan="3" class="text-start">Average total cost</th>
                        <th>${format(result.cost)} chaos</th></tr></tfoot>
                </table>
            </div>
            <p class="small text-muted">Expected consumption · plan for about
                ${format(Math.ceil(result.augmentations))} orbs, up to ${format(count)}.</p>
            Expected total net profit
            <strong class="${tone(result.profit)}">${format(result.profit)} chaos (${percent(result.returnOnCost)})</strong><br>
            ${format(result.sales)} expected successes in total.<br>
            Chance of net profit for a batch of ${format(size)} bases
            <strong>${percent(perBatch)}</strong>${combined}<br>
            <small>Sales must exceed the combined cost of bases and orbs used.${note}</small>`;
    }

    function showDistribution(strategy) {
        element("pricing").hidden = !strategy;
        if (!strategy) return;
        element("distribution-title").textContent = "Results · " + pair(strategy);
        const outcomes = strategy.distribution.map(({label, price, chance}) =>
            [label, percent(chance), format(price), format(price * chance)]);
        outcomes.push(["Failure", percent(1 - strategy.success), "0", "0"]);
        element("distribution").innerHTML = rows(outcomes);
        element("hit-shares").textContent = "Among successful crafts, "
            + strategy.distribution.map(item => percent(item.chance / strategy.success) + " " + item.label).join(" and ") + ".";
        const metrics = [
            ["Average sale price per success", format(strategy.revenue / strategy.success)],
            ["Average cost per base", format(strategy.cost)],
            ["Average profit per base", format(strategy.profit)],
            ["Success chance", percent(strategy.success)],
            ["Chance of net profit", percent(strategy.gain)],
            ["Average bases per success", format(1 / strategy.success)],
        ];
        element("weighted").innerHTML = metrics.map(([label, value]) =>
            `<div class="col-6 col-lg-4"><div class="bg-light rounded p-2">
                <small>${label}</small><strong class="d-block fs-5">${value}</strong></div></div>`).join("");
    }

    let saved = {};
    function price(input, unit) {
        const value = saved[input.id];
        const rate = {Chaos: 1, Exalt: rates[0], Divine: rates[1]}[saved[unit.id]];
        return value ? Number(value) * rate : NaN;
    }

    function render() {
        const pools = levels[element("level").value];
        element("odds").innerHTML = rows(pools.map((pool, index) => [
            names[index], pool.weights.slice(0, 2).join(" / "), pool.weights.slice(2).join(" / "),
            percent(pool.prefix + pool.suffix), percent(pool.addPrefix), percent(pool.addSuffix),
        ]));
        cards.forEach((card, index) => {
            const [buy, cost, life, lifeUnit, noLife, noLifeUnit] = card.querySelectorAll("input, select");
            const strategies = RingCalculator.strategies(pools, rates, price(buy, cost),
                price(life, lifeUnit), price(noLife, noLifeUnit));
            const best = strategies.every(strategy => Number.isFinite(strategy.profit))
                ? strategies.reduce((left, right) => left.profit >= right.profit ? left : right) : null;
            card.querySelector("output").innerHTML = best
                ? `<strong class="fs-4 ${tone(best.profit)}">${RingCalculator.profitLabel(best.profit, rates[0])}</strong> / base<br>
                    Net return <strong class="${tone(best.profit)}">${percent(RingCalculator.returnOnCost(best))}</strong><br>
                    Transmutation → augmentation<br><strong>${pair(best)}</strong><br>
                    Success chance ${percent(best.success)}`
                : missing;
            if (index !== element("tier").selectedIndex) return;
            element("strategies").innerHTML = rows(strategies.map(strategy => [
                names[strategy.transmutation], names[strategy.augmentation], percent(strategy.success),
                format(strategy.cost),
                strategy === best ? "<strong>★ " + format(strategy.profit) + "</strong>" : format(strategy.profit),
            ]));
            const selected = element("pair").value;
            const chosen = selected === "" ? best : strategies[selected];
            showDistribution(element("planner").hidden ? best : Number.isFinite(chosen?.profit) ? chosen : null);
            if (!element("planner").hidden) element("shopping").innerHTML = renderBatch(chosen);
        });
    }

    function timestamp(date) {
        element("saved").textContent = date
            ? "Last price update · " + new Date(date).toLocaleString("en-GB")
            : "No prices entered";
    }


    const unavailable = () => element("saved").textContent = "Local storage unavailable";
    try {
        saved = JSON.parse(localStorage.getItem(key) || "{}");
        // Preserve the old fallback price for either group without an explicit quote.
        cards.forEach((card, index) => {
            const family = index + 1;
            for (const prefix of ["0", "other"]) {
                const suffix = family + "-" + prefix + "-all";
                if (!saved["sale-" + suffix] && saved["sell" + family]) {
                    saved["sale-" + suffix] = saved["sell" + family];
                    saved["unit-" + suffix] = saved["price" + family];
                }
            }
        });
        fields.forEach(field => {
            if (saved[field.id] !== undefined) field.value = saved[field.id];
        });
        timestamp(saved.updated);
    } catch {
        unavailable();
    }
    const status = element("status");
    fields.forEach(field => field.addEventListener("input", () => {
        if (field.closest(".base")) {
            status.textContent = "Prices changed · results still use the last saved prices.";
        } else {
            render();
        }
    }));

    element("save").onclick = () => {
        let firstFamily = -1;
        for (const [index, card] of cards.entries()) {
            const inputs = [...card.querySelectorAll("input")];
            const active = inputs.some(input => input.value !== "" || input.validity.badInput);
            if (active && firstFamily === -1) firstFamily = index;
            for (const input of inputs) {
                input.required = active;
                if (!input.reportValidity()) {
                    status.textContent = "Enter all three prices for family T" + (index + 1) + ".";
                    return;
                }
            }
        }
        if (firstFamily >= 0 && !cards[element("tier").selectedIndex].querySelector("input").value) {
            element("tier").selectedIndex = firstFamily;
        }
        const values = Object.fromEntries(fields.map(input => [input.id, input.value]));
        saved = {...values, updated: Date.now()};
        try {
            localStorage.setItem(key, JSON.stringify(saved));
            timestamp(saved.updated);
            status.textContent = firstFamily < 0 ? "Prices cleared." : "Prices saved · results updated.";
        } catch {
            unavailable();
            status.textContent = "Calculated without saving.";
        }
        render();
    };
    for (const button of ["plan", "compare"]) {
        element(button).onclick = () => {
            const planning = button === "plan";
            element("planner").hidden = !planning;
            render();
            element("comparison").hidden = planning;
            element("plan").classList.toggle("active", planning);
            element("compare").classList.toggle("active", !planning);
        };
    }
    render();
}

if (typeof document === "undefined") {
    module.exports = RingCalculator;
} else {
    initializeRingGuide();
}
