from django.db import models


class ObjectType(models.TextChoices):
    TWO_HANDED = "2H", "2H"
    AGARIC = "AGARIC", "Agaric"
    ALCHEMY = "ALCHEMY", "Alchemy"
    ALCOHOL = "ALCOHOL", "Alcohol"
    ARMOR = "ARMOR", "Armor"
    ARTEFACT = "ARTEFACT", "Artefact"
    BACKPACK = "BACKPACK", "Backpack"
    BAG = "BAG", "Bag"
    BEAN = "BEAN", "Bean"
    BREAD = "BREAD", "Bread"
    BURDOCK = "BURDOCK", "Burdock"
    BUTTER = "BUTTER", "Butter"
    CAPE = "CAPE", "Cape"
    CAPEITEM = "CAPEITEM", "Cape Item"
    CABBAGE = "CABBAGE", "Cabbage"
    CARROT = "CARROT", "Carrot"
    CLOTH = "CLOTH", "Cloth"
    COMFREY = "COMFREY", "Comfrey"
    CONSUMABLE = "CONSUMABLE", "Consumable"
    CORN = "CORN", "Corn"
    CORRUPTED = "CORRUPTED", "Corrupted"
    EGG = "EGG", "Egg"
    ESSENCE = "ESSENCE", "Essence"
    FACTION = "FACTION", "Faction"
    FARM = "FARM", "Farm"
    FIBER = "FIBER", "Fiber"
    FISH = "FISH", "Fish"
    FISHCHOPS = "FISHCHOPS", "Fish Chops"
    FISHINGBAIT = "FISHINGBAIT", "Fishing Bait"
    FISHSAUCE = "FISHSAUCE", "Fish Sauce"
    FLOUR = "FLOUR", "Flour"
    FOCUSPOTION = "FOCUSPOTION", "Focus Potion"
    FOXGLOVE = "FOXGLOVE", "Foxglove"
    FURNITUREITEM = "FURNITUREITEM", "Furniture Item"
    GENERAL = "GENERAL", "General"
    GVGSEASONREWARD = "GVGSEASONREWARD", "GvG Season Reward"
    HEAD = "HEAD", "Head"
    HELLGATE = "HELLGATE", "Hellgate"
    HIDE = "HIDE", "Hide"
    JOURNAL = "JOURNAL", "Journal"
    KILL = "KILL", "Kill"
    LABOURER = "LABOURER", "Labourer"
    LEARNINGPOINTS = "LEARNINGPOINTS", "Learning Points"
    LEATHER = "LEATHER", "Leather"
    LOOTBAG = "LOOTBAG", "Loot Bag"
    LOOTCHEST = "LOOTCHEST", "Loot Chest"
    MAIN = "MAIN", "Main"
    MEAL = "MEAL", "Meal"
    MEAT = "MEAT", "Meat"
    METALBAR = "METALBAR", "Metal Bar"
    MILK = "MILK", "Milk"
    MOUNT = "MOUNT", "Mount"
    MOUNTUPGRADE = "MOUNTUPGRADE", "Mount Upgrade"
    MULLEIN = "MULLEIN", "Mullein"
    OFF = "OFF", "Off Hand"
    ORE = "ORE", "Ore"
    PLANKS = "PLANKS", "Planks"
    PLAYERISLAND = "PLAYERISLAND", "Player Island"
    POTATO = "POTATO", "Potato"
    POTION = "POTION", "Potion"
    PREMIUMITEM = "PREMIUMITEM", "Premium Item"
    PUMPKIN = "PUMPKIN", "Pumpkin"
    QUESTITEM = "QUESTITEM", "Quest Item"
    RANDOM = "RANDOM", "Random"
    RELIC = "RELIC", "Relic"
    ROCK = "ROCK", "Rock"
    RUNE = "RUNE", "Rune"
    SEAWEED = "SEAWEED", "Seaweed"
    SHARD = "SHARD", "Shard"
    SHOES = "SHOES", "Shoes"
    SIEGE = "SIEGE", "Siege"
    SILVERBAG = "SILVERBAG", "Silver Bag"
    SKILLBOOK = "SKILLBOOK", "Skill Book"
    SKIN = "SKIN", "Skin"
    SOUL = "SOUL", "Soul"
    STONEBLOCK = "STONEBLOCK", "Stone Block"
    TEASEL = "TEASEL", "Teasel"
    TREASURE = "TREASURE", "Treasure"
    TRASH = "TRASH", "Trash"
    TURNIP = "TURNIP", "Turnip"
    UNIQUE = "UNIQUE", "Unique"
    VANITY = "VANITY", "Vanity"
    WHEAT = "WHEAT", "Wheat"
    WOOD = "WOOD", "Wood"
    WORM = "WORM", "Worm"
    YARROW = "YARROW", "Yarrow"


RAW_RESOURCE_TYPES = frozenset(
    {
        ObjectType.FIBER,
        ObjectType.HIDE,
        ObjectType.ORE,
        ObjectType.ROCK,
        ObjectType.WOOD,
    }
)

REFINED_RESOURCE_TYPES = frozenset(
    {
        ObjectType.CLOTH,
        ObjectType.LEATHER,
        ObjectType.METALBAR,
        ObjectType.PLANKS,
        ObjectType.STONEBLOCK,
    }
)

POTION_INGREDIENT_RESOURCE_TYPES = frozenset(
    {
        ObjectType.ALCOHOL,
        ObjectType.EGG,
        ObjectType.FOXGLOVE,
    }
)

RESOURCE_TYPES = RAW_RESOURCE_TYPES | REFINED_RESOURCE_TYPES | POTION_INGREDIENT_RESOURCE_TYPES
