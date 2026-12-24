(() => {
    const steps = document.getElementById("prefix-steps");
    const hint = document.getElementById("prefix-hint");
    const keepHint = hint.textContent;
    function updateOrder() {
        const replace = document.getElementById("replace-prefix").checked;
        const first = document.getElementById(replace ? "breach-step" : "exalt-step");
        if (steps.firstElementChild !== first) {
            steps.prepend(first);
        }
        steps.querySelectorAll("[data-number]").forEach((number, index) => {
            number.textContent = index + 2;
        });
        hint.textContent = replace
            ? "Use the Essence before adding modifiers. If the original prefix is the only prefix, it will be replaced."
            : keepHint;
    }
    document.getElementById("prefix-choice").addEventListener("change", updateOrder);
    updateOrder();
})();
