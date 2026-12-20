# Guides POE2

Copier `templates/poe2/craft/example.html` ou `templates/poe2/farming/example.html`
sous un nom court, par exemple `arc-rare.html`. Les exemples restent hors catalogue.

Dans `guides.py`, ajouter la clé correspondant au nom du fichier dans
`CRAFT` ou `FARMING`.

```python
CRAFT = {
    "arc-rare": {"title": "Arc rare", "summary": "Préparer la base et estimer le budget."},
}
```

Lancer `make start` puis ouvrir `/poe2/craft/arc-rare/` avec un compte staff.
Pour le farming, utiliser `/poe2/farming/<slug>/`. Remplacer les liens Trade
par les recherches pertinentes et versionner le catalogue avec le template.

Le bloc `guide_content` accepte du HTML libre. Charger `{% load poe2_prices %}`
dans chaque template qui utilise des prix. Exemples pour Conquerors of Wraeclast :

- `{% price "Orb of Alchemy" %}` affiche les trois équivalents.
- `{% price "Essences:Essence of Battle" 5 "exalted" %}` estime le lot.
- `{% price "Fragments:An Audience with the King" 1 "divine" %}` affiche le prix en Divine.

Utiliser les noms anglais de poe.ninja et les unités chaos, exalted ou divine.
