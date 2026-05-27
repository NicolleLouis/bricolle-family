import pytest

from albion_online.models import Object, Recipe, RecipeDefinition
from albion_online.constants.equipment_category import EquipmentCategory
from albion_online.constants.potion import POTION_RECIPE_DEFINITION
from albion_online.constants.object_type import ObjectType
from albion_online.services.recipe_generation import RecipeGenerationService


GATHERING_GEAR_RECIPE_KEYS = (
    "miner_head",
    "miner_chest",
    "miner_shoe",
    "miner_backpack",
    "harvester_head",
    "harvester_chest",
    "harvester_shoe",
    "harvester_backpack",
    "lumberjack_head",
    "lumberjack_chest",
    "lumberjack_shoe",
    "lumberjack_backpack",
    "quarrier_head",
    "quarrier_chest",
    "quarrier_shoe",
    "quarrier_backpack",
    "skinner_head",
    "skinner_chest",
    "skinner_shoe",
    "skinner_backpack",
    "fisherman_head",
    "fisherman_chest",
    "fisherman_shoe",
    "fisherman_backpack",
)


@pytest.mark.django_db
class TestRecipeGenerationService:
    def test_refresh_recipes_builds_gathering_gear_seed_definitions(self):
        assert RecipeDefinition.objects.filter(key__in=GATHERING_GEAR_RECIPE_KEYS).count() == len(
            GATHERING_GEAR_RECIPE_KEYS
        )

        created_recipes = RecipeGenerationService().refresh_recipes()

        ore_head_recipe = Recipe.objects.get(
            definition__key="miner_head",
            output__aodp_id="T4_HEAD_GATHERER_ORE",
        )
        ore_garb_recipe = Recipe.objects.get(
            definition__key="miner_chest",
            output__aodp_id="T4_ARMOR_GATHERER_ORE",
        )
        ore_backpack_recipe = Recipe.objects.get(
            definition__key="miner_backpack",
            output__aodp_id="T4_BACKPACK_GATHERER_ORE",
        )

        ore_head_inputs = {
            recipe_input.object.aodp_id: recipe_input.quantity for recipe_input in ore_head_recipe.inputs.all()
        }
        ore_garb_inputs = {
            recipe_input.object.aodp_id: recipe_input.quantity for recipe_input in ore_garb_recipe.inputs.all()
        }
        ore_backpack_inputs = {
            recipe_input.object.aodp_id: recipe_input.quantity for recipe_input in ore_backpack_recipe.inputs.all()
        }

        assert created_recipes
        assert Recipe.objects.filter(definition__key__in=GATHERING_GEAR_RECIPE_KEYS).exists()
        assert ore_head_inputs == {"T4_METALBAR": 8}
        assert ore_garb_inputs == {"T4_METALBAR": 16}
        assert ore_backpack_inputs == {"T4_CLOTH": 4, "T4_LEATHER": 4}

        quarrier_head_recipe = Recipe.objects.get(
            definition__key="quarrier_head",
            output__aodp_id="T4_HEAD_GATHERER_ROCK",
        )
        quarrier_garb_recipe = Recipe.objects.get(
            definition__key="quarrier_chest",
            output__aodp_id="T4_ARMOR_GATHERER_ROCK",
        )
        quarrier_shoe_recipe = Recipe.objects.get(
            definition__key="quarrier_shoe",
            output__aodp_id="T4_SHOES_GATHERER_ROCK",
        )

        quarrier_head_inputs = {
            recipe_input.object.aodp_id: recipe_input.quantity for recipe_input in quarrier_head_recipe.inputs.all()
        }
        quarrier_garb_inputs = {
            recipe_input.object.aodp_id: recipe_input.quantity for recipe_input in quarrier_garb_recipe.inputs.all()
        }
        quarrier_shoe_inputs = {
            recipe_input.object.aodp_id: recipe_input.quantity for recipe_input in quarrier_shoe_recipe.inputs.all()
        }

        assert quarrier_head_inputs == {"T4_ORE": 8}
        assert quarrier_garb_inputs == {"T4_ORE": 16}
        assert quarrier_shoe_inputs == {"T4_STONEBLOCK": 8}

        fish_head_recipe = Recipe.objects.get(
            definition__key="fisherman_head",
            output__aodp_id="T4_HEAD_GATHERER_FISH",
        )
        fish_garb_recipe = Recipe.objects.get(
            definition__key="fisherman_chest",
            output__aodp_id="T4_ARMOR_GATHERER_FISH",
        )
        fish_workboot_recipe = Recipe.objects.get(
            definition__key="fisherman_shoe",
            output__aodp_id="T4_SHOES_GATHERER_FISH",
        )
        fish_backpack_recipe = Recipe.objects.get(
            definition__key="fisherman_backpack",
            output__aodp_id="T4_BACKPACK_GATHERER_FISH",
        )

        fish_head_inputs = {
            recipe_input.object.aodp_id: recipe_input.quantity for recipe_input in fish_head_recipe.inputs.all()
        }
        fish_garb_inputs = {
            recipe_input.object.aodp_id: recipe_input.quantity for recipe_input in fish_garb_recipe.inputs.all()
        }
        fish_workboot_inputs = {
            recipe_input.object.aodp_id: recipe_input.quantity for recipe_input in fish_workboot_recipe.inputs.all()
        }
        fish_backpack_inputs = {
            recipe_input.object.aodp_id: recipe_input.quantity for recipe_input in fish_backpack_recipe.inputs.all()
        }

        assert fish_head_inputs == {"T4_LEATHER": 8}
        assert fish_garb_inputs == {"T4_LEATHER": 8}
        assert fish_workboot_inputs == {"T4_LEATHER": 8}
        assert fish_backpack_inputs == {"T4_CLOTH": 4, "T4_LEATHER": 4}

        expected_workboot_inputs = {
            ("miner_shoe", "T4_SHOES_GATHERER_ORE"): {"T4_METALBAR": 8},
            ("harvester_shoe", "T4_SHOES_GATHERER_FIBER"): {"T4_CLOTH": 8},
            ("lumberjack_shoe", "T4_SHOES_GATHERER_WOOD"): {"T4_PLANKS": 8},
            ("quarrier_shoe", "T4_SHOES_GATHERER_ROCK"): {"T4_STONEBLOCK": 8},
            ("skinner_shoe", "T4_SHOES_GATHERER_HIDE"): {"T4_LEATHER": 8},
            ("fisherman_shoe", "T4_SHOES_GATHERER_FISH"): {"T4_LEATHER": 8},
        }
        for (recipe_key, output_aodp_id), expected_inputs in expected_workboot_inputs.items():
            recipe = Recipe.objects.get(definition__key=recipe_key, output__aodp_id=output_aodp_id)
            recipe_inputs = {recipe_input.object.aodp_id: recipe_input.quantity for recipe_input in recipe.inputs.all()}
            assert recipe_inputs == expected_inputs

    def test_refresh_recipes_prefers_the_canonical_object_when_test_data_adds_duplicates(self):
        Object.objects.create(
            aodp_id="TEST_T4_METALBAR_VIEW@2",
            name="Adept's Metal Bar",
            type_id=ObjectType.METALBAR,
            tier=4,
            enchantment=2,
        )

        output_object = Object.objects.create(
            aodp_id="TEST_T4_ARMOR_METALBAR_GENERATION@2",
            name="Test Metalbar Jacket",
            type_id=ObjectType.ARMOR,
            tier=4,
            enchantment=2,
            equipment_category=EquipmentCategory.CHEST,
            crafting_tree="metalbar_chest",
        )
        recipe_definition = RecipeDefinition.objects.create(
            key="test_metalbar_jacket",
            name="Test Metalbar Jacket",
            config={
                "output_filter": {
                    "aodp_id": output_object.aodp_id,
                },
                "output_quantity": 1,
                "inputs": [
                    {
                        "object_filter": {
                            "type": ObjectType.METALBAR,
                        },
                        "tier_mode": "same_as_output",
                        "enchantment_mode": "same_as_output",
                        "quantity": 8,
                    }
                ],
            },
        )
        RecipeDefinition.objects.exclude(key="test_metalbar_jacket").update(is_active=False)

        RecipeGenerationService().refresh_recipes()

        recipe = Recipe.objects.get(output=output_object)
        recipe_inputs = {recipe_input.object.aodp_id for recipe_input in recipe.inputs.all()}

        assert recipe.definition == recipe_definition
        assert recipe_inputs == {"T4_METALBAR_LEVEL2@2"}

    def test_refresh_recipes_deletes_and_rebuilds_existing_recipes(self):
        output_object = Object.objects.create(
            aodp_id="TEST_RECIPE_OUTPUT_GENERATION",
            name="Test Jacket",
            type_id=ObjectType.ARMOR,
            tier=4,
            enchantment=0,
            equipment_category=EquipmentCategory.CHEST,
            crafting_tree="leather_chest",
        )
        leather = Object.objects.get(aodp_id="T4_LEATHER")
        recipe_definition = RecipeDefinition.objects.create(
            key="test_mercenary_jacket",
            name="Test Mercenary Jacket",
            config={
                "output_filter": {
                    "aodp_id": output_object.aodp_id,
                },
                "output_quantity": 1,
                "inputs": [
                    {
                        "object_filter": {
                            "type": leather.type_id,
                        },
                        "tier_mode": "same_as_output",
                        "enchantment_mode": "same_as_output",
                        "quantity": 16,
                    }
                ],
            },
        )
        RecipeDefinition.objects.exclude(key="test_mercenary_jacket").update(is_active=False)

        first_created_recipes = RecipeGenerationService().refresh_recipes()

        recipe = Recipe.objects.get(output=output_object)
        recipe_input = recipe.inputs.get()
        recipe_input.quantity = 1
        recipe_input.save(update_fields=["quantity"])

        second_created_recipes = RecipeGenerationService().refresh_recipes()

        refreshed_recipe = Recipe.objects.get(output=output_object)
        refreshed_recipe_input = refreshed_recipe.inputs.get()

        assert len(first_created_recipes) == 1
        assert len(second_created_recipes) == 1
        assert refreshed_recipe.definition == recipe_definition
        assert refreshed_recipe.output == output_object
        assert refreshed_recipe_input.object == leather
        assert refreshed_recipe_input.quantity == 16

    def test_refresh_recipes_can_use_unenchanted_input_for_enchanted_output(self):
        output_object = Object.objects.create(
            aodp_id="TEST_T4_ARMOR_LEATHER_MORGANA_GENERATION@1",
            name="Adept's Stalker Jacket",
            type_id=ObjectType.ARMOR,
            tier=4,
            enchantment=1,
            equipment_category=EquipmentCategory.CHEST,
            crafting_tree="leather_chest",
        )
        leather = Object.objects.get(aodp_id="T4_LEATHER_LEVEL1@1")
        leather_folds = Object.objects.get(aodp_id="T4_ARTEFACT_ARMOR_LEATHER_MORGANA")
        recipe_definition = RecipeDefinition.objects.create(
            key="test_stalker_jacket",
            name="Test Stalker Jacket",
            config={
                "output_filter": {
                    "aodp_id": output_object.aodp_id,
                },
                "output_quantity": 1,
                "inputs": [
                    {
                        "object_filter": {
                            "type": leather.type_id,
                        },
                        "tier_mode": "same_as_output",
                        "enchantment_mode": "same_as_output",
                        "quantity": 16,
                    },
                    {
                        "object_filter": {
                            "aodp_id__contains": "ARTEFACT_ARMOR_LEATHER_MORGANA",
                            "type": leather_folds.type_id,
                        },
                        "tier_mode": "same_as_output",
                        "enchantment_mode": "none",
                        "quantity": 1,
                    },
                ],
            },
        )
        RecipeDefinition.objects.exclude(key="test_stalker_jacket").update(is_active=False)

        RecipeGenerationService().refresh_recipes()

        recipe = Recipe.objects.get(output=output_object)
        recipe_inputs = {recipe_input.object: recipe_input.quantity for recipe_input in recipe.inputs.all()}

        assert recipe.definition == recipe_definition
        assert recipe_inputs == {
            leather: 16,
            leather_folds: 1,
        }

    def test_refresh_recipes_supports_artifact_recipe_with_custom_leather_quantity(self):
        output_object = Object.objects.create(
            aodp_id="TEST_T4_ARMOR_LEATHER_FEY_GENERATION@2",
            name="Adept's Mistwalker Jacket",
            type_id=ObjectType.ARMOR,
            tier=4,
            enchantment=2,
            equipment_category=EquipmentCategory.CHEST,
            crafting_tree="leather_chest",
        )
        leather = Object.objects.get(aodp_id="T4_LEATHER_LEVEL2@2")
        griffin_feathers = Object.objects.get(aodp_id="T4_ARTEFACT_ARMOR_LEATHER_FEY")
        recipe_definition = RecipeDefinition.objects.create(
            key="test_mistwalker_jacket",
            name="Test Mistwalker Jacket",
            config={
                "output_filter": {
                    "aodp_id": output_object.aodp_id,
                },
                "output_quantity": 1,
                "inputs": [
                    {
                        "object_filter": {
                            "type": leather.type_id,
                        },
                        "tier_mode": "same_as_output",
                        "enchantment_mode": "same_as_output",
                        "quantity": 8,
                    },
                    {
                        "object_filter": {
                            "aodp_id__contains": "ARTEFACT_ARMOR_LEATHER_FEY",
                            "type": griffin_feathers.type_id,
                        },
                        "tier_mode": "same_as_output",
                        "enchantment_mode": "none",
                        "quantity": 1,
                    },
                ],
            },
        )
        RecipeDefinition.objects.exclude(key="test_mistwalker_jacket").update(is_active=False)

        RecipeGenerationService().refresh_recipes()

        recipe = Recipe.objects.get(output=output_object)
        recipe_inputs = {recipe_input.object: recipe_input.quantity for recipe_input in recipe.inputs.all()}

        assert recipe.definition == recipe_definition
        assert recipe_inputs == {
            leather: 8,
            griffin_feathers: 1,
        }

    def test_refresh_recipes_builds_potion_recipe_definition(self):
        output_object = Object.objects.get(aodp_id="T6_POTION_HEAL")
        foxglove = Object.objects.get(aodp_id="T6_FOXGLOVE")
        goose_eggs = Object.objects.get(aodp_id="T5_EGG")
        potato_schnaps = Object.objects.get(aodp_id="T6_ALCOHOL")

        RecipeDefinition.objects.exclude(key=POTION_RECIPE_DEFINITION["key"]).update(is_active=False)

        recipe = Recipe.objects.get(definition__key=POTION_RECIPE_DEFINITION["key"], output=output_object)
        recipe.inputs.first().delete()
        created_recipes = RecipeGenerationService().refresh_recipes()

        recipe_inputs = {recipe_input.object: recipe_input.quantity for recipe_input in recipe.inputs.all()}

        assert created_recipes
        assert recipe.output_quantity == 5
        assert recipe.definition.key == POTION_RECIPE_DEFINITION["key"]
        assert recipe_inputs == {
            foxglove: 72,
            goose_eggs: 18,
            potato_schnaps: 18,
        }
