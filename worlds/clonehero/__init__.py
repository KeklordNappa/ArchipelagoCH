import math
from typing import Dict, Any, List
from BaseClasses import Region, Tutorial, ItemClassification
from worlds.AutoWorld import World, WebWorld
from .Items import CloneHeroItem, item_table
from .Locations import CloneHeroLocation, location_table
from .Options import CloneHeroOptions, GoalType
from worlds.LauncherComponents import Component, components, Type, launch_subprocess

def launch_client():
    from .CHAPClient import launch
    launch_subprocess(launch, name="CHAPClient")

components.append(Component(
    "Clone Hero Client",
    func=launch_client,
    component_type=Type.CLIENT
))

class CloneHeroWeb(WebWorld):
    theme = "partyTime"
    tutorials = [Tutorial(
        "Multiworld Setup Guide",
        "A guide to setting up Archipelago for Clone Hero.",
        "English",
        "setup_en.md",
        "setup/en",
        ["KeklordNappa"]
    )]

class CloneHeroWorld(World):
    game = "Clone Hero"
    web = CloneHeroWeb()
    options_dataclass = CloneHeroOptions
    options: CloneHeroOptions

    item_name_to_id = {name: data.code for name, data in item_table.items()}
    location_name_to_id = {name: data.code for name, data in location_table.items()}

    setlists: Dict[str, int]
    setlist_names: Dict[int, str]
    setlist_count: int

    def create_item(self, name: str) -> CloneHeroItem:
        data = item_table[name]
        return CloneHeroItem(name, data.classification, data.code, self.player)

    def create_event(self, name: str) -> CloneHeroItem:
        return CloneHeroItem(name, ItemClassification.progression, None, self.player)

    def create_regions(self) -> None:
        menu_region = Region("Menu", self.player, self.multiworld)
        self.multiworld.regions.append(menu_region)

        active_songs = self.options.song_library.value
        if not active_songs:
            raise ValueError(f"Player {self.player_name} has an empty song_library.")

        # Normalize the setlists defined in the generated yaml
        indices = sorted({int(meta.get("setlist", 0)) for meta in active_songs.values()})
        index_remap = {idx: norm_idx for norm_idx, idx in enumerate(indices)}

        self.setlists = {}
        self.setlist_names = {}
        self.setlist_count = len(indices)
        self.encore_clear_locations = []
        encore_idx = self.setlist_count - 1

        # get number of songs that aren't encores for goal calcs
        nonencore_count = sum(
            1 for s, meta in active_songs.items()
            if f"{s} - Clear" in location_table and index_remap[int(meta.get("setlist", 0))] < encore_idx
        )

        # get number of songs and stars needed based on options
        self.songs_needed = max(1, math.ceil(nonencore_count * (self.options.goal_songs_required.value / 100)))
        self.stars_needed = max(1, math.ceil((nonencore_count * 7) * (self.options.goal_stars_required.value / 100)))


        regions: Dict[int, Region] = {}
        for idx in range(self.setlist_count):
            region = Region(f"Setlist {idx}", self.player, self.multiworld)
            self.multiworld.regions.append(region)
            regions[idx] = region

            entrance = menu_region.connect(region)
            if idx == encore_idx:
                goal_mode = self.options.goal_type.value
                if goal_mode == GoalType.option_songs:
                    entrance.access_rule = lambda state, req=idx, songs=self.songs_needed: (
                            state.has("Progressive Setlist", self.player, req) and state.has("Event: Song Cleared",
                                                                                             self.player, songs)
                    )
                elif goal_mode == GoalType.option_stars:
                    entrance.access_rule = lambda state, req=idx, stars=self.stars_needed: (
                            state.has("Progressive Setlist", self.player, req) and state.has("Event: Gameplay Star",
                                                                                             self.player, stars)
                    )
                else:  # GoalType.option_item
                    entrance.access_rule = lambda state, req=idx: state.has("Progressive Setlist", self.player, req)
            elif idx > 0:
                entrance.access_rule = (
                    lambda state, req=idx: state.has("Progressive Setlist", self.player, req)
                )

        for slot_name, meta in active_songs.items():
            if f"{slot_name} - Clear" not in location_table: continue

            setlist = int(meta.get("setlist", 0))
            idx = index_remap[setlist]
            self.setlists[slot_name] = idx

            if idx not in self.setlist_names:
                self.setlist_names[idx] = str(meta.get("setlist_name", f"Setlist {idx+1}"))


            tgt_region = regions[idx]
            if idx == encore_idx:
                self.encore_clear_locations.append(f"{slot_name} - Clear")
            else:
                clear_evt = CloneHeroLocation(self.player, f"{slot_name} - Event Clear", None, tgt_region)
                clear_evt.place_locked_item(self.create_event("Event: Song Cleared"))
                tgt_region.locations.append(clear_evt)

                for star_num in range(1, 8):
                    star_evt = CloneHeroLocation(self.player, f"{slot_name} - Event Star {star_num}", None, tgt_region)
                    star_evt.place_locked_item(self.create_event("Event: Gameplay Star"))
                    tgt_region.locations.append(star_evt)

            check_suffixes = ["Clear"]
            clear_stars = self.options.clear_check_stars.value
            perf_stars = self.options.performance_check_stars.value

            # append additional checks
            if perf_stars > 0 and perf_stars > clear_stars:
                check_suffixes.append("Performance")
            if self.options.include_fc_checks:
                check_suffixes.append("FC")

            for suffix in check_suffixes:
                loc_name = f"{slot_name} - {suffix}"
                if loc_name not in location_table: continue

                loc_data = location_table[loc_name]
                loc = CloneHeroLocation(self.player, loc_name, loc_data.code, tgt_region)
                tgt_region.locations.append(loc) # Don't need an access rule because inherited from entrance


    def set_rules(self) -> None:
        self.multiworld.completion_condition[self.player] = lambda state: all(
            state.can_reach_location(loc, self.player) for loc in self.encore_clear_locations
        )

    def create_items(self) -> None:
        pool: List[CloneHeroItem] = []

        prog_setlists_needed = max(0, self.setlist_count - 1)
        for _ in range(prog_setlists_needed):
            pool.append(self.create_item("Progressive Setlist"))

        pool.append(self.create_item("Star Power"))

        total_locs = len(self.multiworld.get_unfilled_locations(self.player))
        filler_items = ["Star Power Up", "Multiplier Up"]
        trap_items = ["Lefty Flip Trap", "Lights Out Trap", "Note Speed Trap"]

        while len(pool) < total_locs:
            if self.multiworld.random.random() < .25:
                pool.append(self.create_item(self.multiworld.random.choice(trap_items)))
            else: pool.append(self.create_item(self.multiworld.random.choice(filler_items)))

        self.multiworld.itempool += pool


    def fill_slot_data(self) -> Dict[str, Any]:
        return {
            "song_library": self.options.song_library.value,
            "setlists": self.setlists,
            "setlist_names": self.setlist_names,
            "setlist_count": self.setlist_count,
            "goal_type": self.options.goal_type.value,
            "songs_needed": self.songs_needed,
            "stars_needed": self.stars_needed,
            "clear_check_stars": self.options.clear_check_stars.value,
            "performance_check_stars": self.options.performance_check_stars.value,
            "include_fc_checks": bool(self.options.include_fc_checks.value),
            "sudden_death": bool(self.options.sudden_death.value),
        }
