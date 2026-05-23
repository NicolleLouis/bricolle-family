from albion_online.constants.object_type import (
    REFINED_RESOURCE_TYPES,
    RAW_RESOURCE_TYPES,
    RESOURCE_TYPES,
    ObjectType,
)


def test_resource_types_include_raw_and_refined_resources():
    assert RAW_RESOURCE_TYPES == frozenset(
        {
            ObjectType.FIBER,
            ObjectType.HIDE,
            ObjectType.ORE,
            ObjectType.ROCK,
            ObjectType.WOOD,
        }
    )
    assert REFINED_RESOURCE_TYPES == frozenset(
        {
            ObjectType.CLOTH,
            ObjectType.LEATHER,
            ObjectType.METALBAR,
            ObjectType.PLANKS,
            ObjectType.STONEBLOCK,
        }
    )
    assert RESOURCE_TYPES == RAW_RESOURCE_TYPES | REFINED_RESOURCE_TYPES
