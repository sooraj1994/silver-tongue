"""World data: items, customer ranks, personalities, motives and daily news."""

# key: (name, category, base market value, icon kind, colour)
ITEMS = {
    "bread": ("Honey Loaf", "provisions", 6, "bread", "#d9a05b"),
    "cheese": ("Wheel of Cheese", "provisions", 12, "cheese", "#f2c14e"),
    "ale": ("Cask Ale", "provisions", 15, "mug", "#c98a3a"),
    "herbs": ("Moonwort Bundle", "remedies", 18, "herb", "#6abf69"),
    "rope": ("Elven Rope", "gear", 22, "rope", "#cbb98f"),
    "lantern": ("Storm Lantern", "gear", 30, "lantern", "#ffcf5c"),
    "boots": ("Traveller's Boots", "armour", 35, "boots", "#8a5a34"),
    "dagger": ("Iron Dagger", "weapons", 38, "dagger", "#b8c0cc"),
    "potion_heal": ("Healing Potion", "remedies", 45, "potion", "#e0474c"),
    "map": ("Dungeon Map", "curios", 55, "scroll", "#d8c08c"),
    "pelt": ("Direwolf Pelt", "curios", 60, "pelt", "#7c7f8c"),
    "helm": ("Iron Helm", "armour", 70, "helm", "#9aa5b1"),
    "potion_mana": ("Mana Draught", "remedies", 75, "potion", "#4a7de0"),
    "bow": ("Yew Longbow", "weapons", 85, "bow", "#a06a3a"),
    "shield": ("Oak Shield", "armour", 90, "shield", "#3f7a4f"),
    "sword": ("Steel Longsword", "weapons", 110, "sword", "#cfd8e3"),
    "axe": ("Dwarven War Axe", "weapons", 150, "axe", "#aab4c4"),
    "scroll_fire": ("Scroll of Fireball", "arcana", 170, "scroll", "#e8763a"),
    "spellbook": ("Apprentice Spellbook", "arcana", 220, "book", "#6a4bb5"),
    "goblet": ("Silver Goblet", "finery", 240, "goblet", "#d5dbe6"),
    "chain": ("Chainmail Hauberk", "armour", 280, "armour", "#8d99a8"),
    "ring": ("Ring of Warding", "finery", 420, "ring", "#5cc8e0"),
    "staff": ("Stormwood Staff", "arcana", 520, "staff", "#7ad0ff"),
    "amulet": ("Sapphire Amulet", "finery", 680, "amulet", "#3b6fe0"),
    "plate": ("Knight's Plate", "armour", 900, "armour", "#dfe6ef"),
    "flamebrand": ("Flamebrand Sword", "weapons", 1300, "sword", "#ff7a3c"),
    "gem": ("Dragon's Eye Ruby", "finery", 1800, "gem", "#e02d4f"),
    "phoenix": ("Phoenix Elixir", "remedies", 2100, "potion", "#ffb02e"),
    "tome": ("Tome of the Archmage", "arcana", 2800, "book", "#b02e6b"),
    "crown": ("Crown of the Lost King", "finery", 4500, "crown", "#ffd24a"),
}

QUALITY = {"worn": 0.65, "sound": 1.0, "pristine": 1.35}

START_STOCK = ["bread", "ale", "herbs", "rope", "dagger", "potion_heal", "boots", "helm"]

# Who can walk in. Add "army" to bring back the garrison soldiers and captains.
ROLES = ("civilian", "adventurer", "noble")

# A customer's budget is a random amount from their rank's purse range. Only nobles are truly rich.
# rank: faction, title, minimum hidden reputation, spawn weight, purse range,
# categories they deal in, look (used by the sprite painter)
RANKS = [
    dict(id="peasant", faction="civilian", title="Farmhand", rep=0, weight=9, purse=(20, 80),
         likes=["provisions", "gear", "remedies", "armour"], look="peasant"),
    dict(id="towns", faction="civilian", title="Townsfolk", rep=0, weight=10, purse=(40, 150),
         likes=["provisions", "gear", "remedies", "armour", "curios", "weapons"], look="towns"),
    dict(id="merchant", faction="civilian", title="Travelling Merchant", rep=28, weight=6, purse=(100, 300),
         likes=["provisions", "curios", "finery", "arcana", "gear"], look="merchant"),
    dict(id="bronze", faction="adventurer", title="Bronze-rank Adventurer", rep=8, weight=10, purse=(60, 200),
         likes=["weapons", "armour", "remedies", "gear", "curios"], look="rogue"),
    dict(id="silver", faction="adventurer", title="Silver-rank Adventurer", rep=32, weight=9, purse=(120, 350),
         likes=["weapons", "armour", "remedies", "arcana", "curios"], look="fighter"),
    dict(id="gold", faction="adventurer", title="Gold-rank Adventurer", rep=54, weight=8, purse=(200, 500),
         likes=["weapons", "armour", "remedies", "arcana", "finery"], look="mage"),
    dict(id="soldier", faction="army", title="Garrison Soldier", rep=18, weight=8, purse=(60, 260),
         likes=["weapons", "armour", "provisions", "remedies", "gear"], look="soldier"),
    dict(id="captain", faction="army", title="Army Captain", rep=44, weight=7, purse=(180, 450),
         likes=["weapons", "armour", "remedies"], look="captain"),
    dict(id="minor", faction="noble", title="Lesser Noble", rep=60, weight=8, purse=(1200, 4000),
         likes=["finery", "arcana", "curios", "weapons"], look="noble"),
    dict(id="high", faction="noble", title="High Noble", rep=80, weight=7, purse=(3000, 9000),
         likes=["finery", "arcana", "weapons", "armour", "remedies"], look="highnoble"),
]
RANK = {r["id"]: r for r in RANKS}

# Heard at closing time when a new sort of customer starts taking notice. Never a number.
WHISPERS = {
    "soldier": "Two garrison soldiers were seen reading your shop sign.",
    "merchant": "A merchant caravan has marked your street on its map.",
    "silver": "Someone pinned your shop's name to the guild noticeboard.",
    "captain": "The barracks quartermaster asked the baker about you.",
    "gold": "They say the guild's best now mention your shop by name.",
    "minor": "A carriage with a painted crest slowed outside your door.",
    "high": "Your name was spoken at the duke's own table.",
}

# speed: voice speed. greed: how far openings sit from fair. give: how fast they concede.
PERSONALITIES = [
    dict(id="gruff", desc="gruff, blunt and impatient", likes="straight talk and proof of quality",
         hates="flattery and long speeches", greed=.30, give=.30, patience=5, speed=1.0),
    dict(id="cheerful", desc="cheerful, chatty and easily charmed", likes="friendliness, jokes and stories",
         hates="coldness", greed=.18, give=.50, patience=8, speed=1.08),
    dict(id="shrewd", desc="shrewd, dry and calculating", likes="logic, market facts and bundled value",
         hates="vague claims and pressure", greed=.38, give=.25, patience=7, speed=.98),
    dict(id="nervous", desc="nervous, timid and apologetic", likes="kindness and reassurance",
         hates="being rushed or shouted at", greed=.14, give=.50, patience=5, speed=1.05),
    dict(id="proud", desc="proud, boastful and theatrical", likes="flattery and respect for their deeds",
         hates="any slight to their honour", greed=.25, give=.42, patience=5, speed=.96),
    dict(id="weary", desc="weary, soft-spoken and honest", likes="sincerity and sympathy",
         hates="trickery and hard selling", greed=.15, give=.40, patience=6, speed=.90),
    dict(id="sly", desc="sly, teasing and full of half-truths", likes="wit and cunning",
         hates="lectures and naivety", greed=.40, give=.34, patience=7, speed=1.02),
]

# (what drives them, how urgent it is 0..1)
MOTIVES_BUY = {
    "civilian": [("it is a gift for your sister's wedding tomorrow", .8), ("your old one broke this morning", .5),
                 ("your sick child needs you home quickly", .7), ("you simply fancied treating yourself", .1),
                 ("your neighbour has one and you are jealous", .4)],
    "adventurer": [("your party leaves for the Hollow Crypt at dawn", .9), ("your last one was eaten by a slime", .5),
                   ("you want to impress the guild receptionist", .4), ("you are stocking up between quests", .1),
                   ("a rival party is racing you to the same dungeon", .7)],
    "army": [("your unit marches north within two days", .8), ("inspection is tomorrow and you lost yours", .9),
             ("the army stores only hand out rubbish", .4), ("you are preparing for a quiet posting", .1)],
    "noble": [("you need it for a masquerade tonight", .9), ("a rival house owns a finer one", .7),
              ("it completes your private collection", .5), ("you are merely amusing yourself", .1)],
}
MOTIVES_SELL = {
    "civilian": [("the rent is overdue and you need coin today", .9), ("you are clearing out your late uncle's house", .3),
                 ("you are saving to open a bakery", .4), ("you found it while ploughing a field", .3)],
    "adventurer": [("it is dungeon loot you cannot use", .3), ("you owe the guild healer money", .9),
                   ("your pack is too heavy to carry", .5), ("you are retiring from adventuring", .4)],
    "army": [("you lost your pay at dice", .9), ("you have been issued a better one", .3),
             ("you are being discharged and need travel money", .6)],
    "noble": [("you have secret gambling debts and must stay discreet", .9), ("it clashes with your new curtains", .1),
              ("an unwanted gift from a suitor", .3)],
}
STOLEN_STORY = "you stole it last night; you claim it was inherited, but your story is thin and changes if pressed"

NEWS = [
    ("A quiet morning in Brindleford.", {}),
    ("Goblin raids on the north road! Arms are in demand.", {"weapons": 1.3, "armour": 1.25}),
    ("A fever spreads through the lower town.", {"remedies": 1.4}),
    ("The harvest festival begins!", {"provisions": 1.5, "finery": 1.1}),
    ("A new dungeon was found beneath the old mill.", {"gear": 1.4, "curios": 1.25, "remedies": 1.15}),
    ("Peace treaty signed. The armouries are overflowing.", {"weapons": .75, "armour": .8}),
    ("The mage college is holding examinations.", {"arcana": 1.3}),
    ("A jewel caravan arrived. Trinkets are cheap.", {"finery": .75}),
    ("The duke announced a grand ball.", {"finery": 1.35}),
    ("A bumper crop has filled the granaries.", {"provisions": .7}),
]

RACES = {  # skin tones, playback pitch for the voice
    "human": (["#f0c39a", "#d79b6c", "#a86c43", "#74462c"], 1.0),
    "elf": (["#f6d8bd", "#e2b58f", "#b98a66"], 1.05),
    "dwarf": (["#e8ad84", "#c98560", "#8f5a3c"], .88),
    "halfling": (["#f3c79d", "#cf9466", "#8d5b39"], 1.14),
    "orc": (["#86a65a", "#6d8c4c", "#94a878"], .84),
}
HAIR = ["#2b1d16", "#5a3620", "#8f5527", "#c98b3c", "#e4c36b", "#b5432b", "#8b8f99", "#ddd9cf"]

FIRST = {
    "f": ["Mira", "Elsbeth", "Tilda", "Rowena", "Sable", "Ysolde", "Brakka", "Nettie", "Oriel", "Hesper", "Wren", "Dagny"],
    "m": ["Tobin", "Garrick", "Aldous", "Finch", "Borin", "Corvin", "Hob", "Lucan", "Osric", "Thorne", "Pip", "Magnar"],
}
LAST = ["Ashdown", "Barleymow", "Copperkettle", "Duskwater", "Emberly", "Fairweather", "Grimshaw", "Hollowell",
        "Ironfoot", "Larkspur", "Mossbeard", "Nightingale", "Pennywhistle", "Quickthorn", "Ravensworth", "Stonebridge"]


# Words a shopkeeper might use for each kind of item, so a substitute can be offered by voice.
SPOKEN = {
    "bread": "bread loaf", "cheese": "cheese", "mug": "ale beer", "herb": "herb moonwort", "rope": "rope", "lantern": "lantern lamp",
    "boots": "boot", "dagger": "dagger knife", "potion": "potion elixir draught draft", "scroll": "scroll map", "pelt": "pelt fur",
    "helm": "helm helmet", "bow": "bow longbow", "shield": "shield", "sword": "sword longsword blade", "axe": "axe ax",
    "book": "book spellbook tome", "goblet": "goblet cup", "armour": "armour armor chainmail hauberk plate", "ring": "ring",
    "staff": "staff", "amulet": "amulet necklace", "gem": "ruby gem", "crown": "crown",
}
