(() => {
    const prices = document.querySelectorAll('#outcomes input[type="number"][name^="sale_"]');
    const filter = document.getElementById("filter-sales");
    let missingOnly = false;

    function update() {
        let missing = 0;
        for (const price of prices) {
            const empty = price.value === "";
            if (empty) missing++;
            const row = price.closest("tr");
            row.classList.toggle("table-warning", empty);
            row.hidden = missingOnly && !empty && price !== document.activeElement;
        }
        document.getElementById("missing-sales").textContent = missing + " of " + prices.length + " missing";
        filter.textContent = missingOnly ? "Show all" : "Show missing only";
    }

    filter.hidden = false;
    filter.addEventListener("click", () => {
        missingOnly = !missingOnly;
        update();
    });
    for (const price of prices) price.addEventListener("input", update);
    document.getElementById("clear-sales").addEventListener("submit", (event) => {
        if (!window.confirm("Delete all saved sale prices for this craft? Saved base prices will stay. Unsaved edits will be lost.")) {
            event.preventDefault();
        }
    });
    update();
})();
