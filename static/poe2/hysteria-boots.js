(() => {
    const key = "poe2:conquerors:hysteria-boots:" + document.currentScript.dataset.owner;
    const form = document.getElementById("boots-prices");
    const status = document.getElementById("boots-saved");
    const fields = form.querySelectorAll("input[type=number]");

    try {
        const saved = JSON.parse(localStorage.getItem(key));
        status.textContent = saved?.updated
            ? "Last price update · " + new Date(saved.updated).toLocaleString("en-GB")
            : "No prices entered";
        // Keep submitted values aligned with the server-rendered result or errors.
        if (saved && !location.search) {
            for (const field of fields) {
                field.value = saved[field.name] ?? "";
            }
        }
    } catch {
        status.textContent = "Local storage unavailable";
    }

    form.addEventListener("submit", () => {
        const prices = {updated: Date.now()};
        for (const field of fields) prices[field.name] = field.value;
        try {
            localStorage.setItem(key, JSON.stringify(prices));
        } catch {
            status.textContent = "Local storage unavailable";
        }
    });
})();
