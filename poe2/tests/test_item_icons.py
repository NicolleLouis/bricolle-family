from django.template import Context, Template


def test_crafting_icons_follow_item_names():
    template = Template("{% load poe2_prices %}{% item_icon name 28 %}")
    for name in ("Orb of Transmutation", "Greater Essence of the Mind", "Perfect Essence of Ice"):
        icon = template.render(Context({"name": name}))
        assert f'poe2/items/{name.lower().replace(" ", "-")}.webp' in icon
        assert 'width="28" height="28"' in icon
        assert 'alt=""' in icon
    assert template.render(Context({"name": "Unknown Essence"})) == ""
