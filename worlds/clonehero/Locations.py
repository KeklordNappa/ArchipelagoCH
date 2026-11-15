from typing import Dict, NamedTuple
from BaseClasses import Location
from .Items import BASE_ID, MAX_TIERS, MAX_SONGS_PER_TIER

class CloneHeroLocation(Location):
    game: str = "Clone Hero"

class LocationData(NamedTuple):
    code: int
    tier: int
    check_type: str  # "clear", "performance", or "fc"

location_table: Dict[str, LocationData] = {}

offset = 1000
for tier in range(1, MAX_TIERS + 1):
    for song in range(1, MAX_SONGS_PER_TIER + 1):
        base_slot = f"Set {tier:02d} Song {song:02d}"

        location_table[f"{base_slot} - Clear"] = LocationData(BASE_ID + offset, tier, "clear")
        location_table[f"{base_slot} - Performance"] = LocationData(BASE_ID + offset + 1, tier, "performance")
        location_table[f"{base_slot} - FC"] = LocationData(BASE_ID + offset + 2, tier, "fc")
        offset += 3