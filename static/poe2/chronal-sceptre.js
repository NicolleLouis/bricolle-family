(() => {
    const form = document.getElementById("chronal-prices");
    const trades = JSON.parse(document.getElementById("chronal-trades").textContent);
    const level = form.elements.item_level;

    function updateTradeLinks() {
        const links = trades[level.value];
        for (const name of Object.keys(trades[82])) {
            const amount = form.elements[name];
            const column = amount.closest(".col-12");
            column.hidden = !links[name];
            amount.required = Boolean(links[name]) && !name.startsWith("premium_");
            const link = column.querySelector("a");
            link.hidden = !links[name];
            if (links[name]) link.href = links[name];
        }
    }

    level.addEventListener("change", updateTradeLinks);
    updateTradeLinks();
})();
