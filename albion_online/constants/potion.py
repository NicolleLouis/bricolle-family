POTION_RECIPE_KEY = "healing_potion"
POTION_DETAIL_KEY = "healing_potion_t6"

POTION_RECIPE_DEFINITION = {
    "key": POTION_RECIPE_KEY,
    "name": "Healing Potion recipes",
    "config": {
        "output_filter": {
            "aodp_id": "T6_POTION_HEAL",
        },
        "output_quantity": 5,
        "inputs": [
            {
                "object_filter": {
                    "aodp_id": "T6_FOXGLOVE",
                },
                "quantity": 72,
            },
            {
                "object_filter": {
                    "aodp_id": "T5_EGG",
                },
                "quantity": 18,
            },
            {
                "object_filter": {
                    "aodp_id": "T6_ALCOHOL",
                },
                "quantity": 18,
            },
        ],
    },
}
