const assert = require("node:assert/strict");
const test = require("node:test");
const {readFileSync} = require("node:fs");
const {runInNewContext} = require("node:vm");
const script = readFileSync(require.resolve("../../static/poe2/hysteria-boots.js"), "utf8");

test("Compute saves prices per user and reload preserves the timestamp and submitted values", () => {
    const storage = new Map();
    function visit(owner, search = "") {
        const fields = [{name: "base", value: ""}, {name: "sale", value: ""}];
        const status = {};
        const form = {
            querySelectorAll: () => fields,
            addEventListener(event, callback) { this[event] = callback; },
        };
        runInNewContext(script, {
            document: {
                currentScript: {dataset: {owner}},
                getElementById: id => id === "boots-prices" ? form : status,
            },
            location: {search},
            localStorage: {getItem: key => storage.get(key) ?? null, setItem: (key, value) => storage.set(key, value)},
        });
        return {fields, form, status};
    }
    const first = visit(1);
    first.fields[0].value = "0";
    first.fields[1].value = "1.5";
    first.form.submit();
    const saved = [...storage.values()][0];
    const restored = visit(1);
    assert.deepEqual(restored.fields.map(field => field.value), ["0", "1.5"]);
    assert.ok(restored.status.textContent.includes(new Date(JSON.parse(saved).updated).toLocaleString("en-GB")));
    assert.equal(visit(1, "?base=9").fields[0].value, "");
    assert.equal(visit(2).fields[1].value, "");
    assert.deepEqual([...storage.values()], [saved]);
});
