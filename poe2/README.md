# POE2 guides

Write all guides and interface text in English. Use the English game client's names
for affixes, orbs, currencies, items and skills.

Copy `templates/poe2/craft/example.html` or `templates/poe2/farming/example.html`
to a short filename such as `rare-bow.html`. Keep examples out of the catalogue.
Add a matching key to `CRAFT` or `FARMING` in `guides.py`.

```python
CRAFT = {
    "rare-bow": {"title": "Rare Bow", "summary": "Prepare the base and estimate the budget."},
}
```

Run `make start` and open `/poe2/craft/rare-bow/` or `/poe2/farming/<slug>/` as staff.
Replace the Trade links with relevant searches and commit the template and catalogue together.

Use HTML in the `guide_content` block. Load `{% load poe2_prices %}` in templates
that display prices. Use English poe.ninja names and chaos, exalted or divine units.

- `{% price "Orb of Alchemy" %}` shows all three currency equivalents.
- `{% price "Essences:Essence of Battle" 5 "exalted" %}` estimates a batch price.
- `{% price "Fragments:An Audience with the King" 1 "divine" %}` shows the price in Divine Orbs.
