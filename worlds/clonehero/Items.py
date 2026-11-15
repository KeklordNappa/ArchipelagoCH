from typing import Dict, NamedTuple
from BaseClasses import Item, ItemClassification

BASE_ID = 77400000
MAX_TIERS = 100
MAX_SONGS_PER_TIER = 999

class CloneHeroItem(Item):
    game: str = "Clone Hero"

class ItemData(NamedTuple):
    code: int
    classification: ItemClassification

item_table: Dict[str, ItemData] = {
    "Progressive Setlist": ItemData(BASE_ID + 1, ItemClassification.progression),
    "Star Power": ItemData(BASE_ID + 2, ItemClassification.progression),

    # Filler buff
    "Star Power Up": ItemData(BASE_ID + 10, ItemClassification.filler),
    "Multiplier Up": ItemData(BASE_ID + 11, ItemClassification.filler),
    
    # Traps
    "Lefty Flip Trap": ItemData(BASE_ID + 20, ItemClassification.trap),
    "Lights Out Trap": ItemData(BASE_ID + 21, ItemClassification.trap),
    "Note Speed Trap": ItemData(BASE_ID + 22, ItemClassification.trap),
}