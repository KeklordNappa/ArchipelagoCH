import os
import re
import json
import hashlib
import configparser
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import yaml

def compute_song_hash(song_dir: Path) -> str:
    """
    Computes a deterministic hash from the chart file and song.ini of a song.
    """
    hasher = hashlib.sha256()
    for filename in ("notes.chart", "notes.mid", "song.ini"):
        file_path = song_dir / filename
        if file_path.exists():
            hasher.update(file_path.read_bytes())
    return hasher.hexdigest()[:16]


def parse_song_ini(path: Path) -> dict:
    """
    Reads the name, artist, and charter from a song.ini file.
    """
    cfg = configparser.ConfigParser(strict=False)
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            cfg.read(path, encoding=encoding)
            break
        except UnicodeDecodeError: continue

    sections = cfg.sections()
    if "song" in sections: section = "song"
    elif "Song" in sections: section = "Song"
    elif sections: section = sections[0]
    else: return{"name": path.parent.name, "artist": "Unknown Artist", "charter": "Unknown Charter"}

    name = cfg.get(section, "name", fallback=path.parent.name).strip()
    artist = cfg.get(section, "artist", fallback="Unknown Artist").strip()
    charter = cfg.get(section, "charter", fallback="Unknown Charter").strip()
    return {"name": name, "artist": artist, "charter": charter}

def clean_tier_name(folder: str) -> str:
    """
    Strips prefixes and other additions from the name to get a nicer version of the setlist name
    """
    clean = re.sub(r"^\d+\s*[-._]\s*", "", folder).strip() # god i hate regex
    return clean if clean else folder


class CloneHeroYamlGenerator(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("Clone Hero Yaml Generator")
        self.geometry("550x500")
        self.resizable(width=False, height=False)
        self._build_ui()

    def _build_ui(self):
        pad = {"padx": 12, "pady": 6}

        # - SETUP OPTIONS -
        dir_frame = ttk.LabelFrame(self, text="Clone Hero Setup", padding=10)
        dir_frame.pack(fill="x", **pad)

        # clone hero directory
        ttk.Label(dir_frame, text="Clone Hero Directory:").grid(column=0, row=0, **pad)
        self.ch_directory = tk.StringVar()
        ttk.Entry(dir_frame, textvariable=self.ch_directory, width=44).grid(column=0, row=1, **pad)
        ttk.Button(dir_frame, text="Browse...", command=self._browse_ch_dir).grid(column=0, row=2, **pad)

        # player name
        ttk.Label(dir_frame, text="Player Name:").grid(column=1, row=0, **pad)
        self.plr_name = tk.StringVar(value="Player1")
        ttk.Entry(dir_frame, textvariable=self.plr_name, width=30).grid(column=1, row=1, **pad)

        # - AP OPTIONS -
        opt_frame = ttk.LabelFrame(self, text="Clone Hero Options", padding=10)
        opt_frame.pack(fill="x", **pad)

        # goal type
        ttk.Label(opt_frame, text="Final Set Unlock Condition:").grid(column=0, row=0, **pad)
        self.goal_type = tk.StringVar(value="songs")
        ttk.Combobox(opt_frame, textvariable=self.goal_type, values=["songs", "stars", "item"], state="readonly", width=18).grid(column=1, row=0, **pad)

        # goal songs req
        self.goal_songs_required = tk.IntVar(value=70)
        self._add_slider(opt_frame, "Percent Songs Required to Unlock Encore:", 1, self.goal_songs_required, 5, 100,
                         pad)

        # goal stars req
        self.goal_stars_required = tk.IntVar(value=60)
        self._add_slider(opt_frame, "Percent Stars Required to Unlock Encore:", 2, self.goal_stars_required, 5, 100,
                         pad)

        # clear stars
        self.clear_stars = tk.IntVar(value=0)
        self._add_slider(opt_frame, "Stars Needed for Clear Check:", 3, self.clear_stars, 0, 7, pad)

        # performance stars
        self.performance_stars = tk.IntVar(value=3)
        self._add_slider(opt_frame, "Stars Needed for Performance Check:", 4, self.performance_stars, 0, 7, pad)

        # fc checks
        ttk.Label(opt_frame, text="Include Full Combo Checks:").grid(column=0, row=5, sticky="w", **pad)
        self.include_fc_checks = tk.BooleanVar(value=False)
        ttk.Checkbutton(opt_frame, variable=self.include_fc_checks).grid(column=1, row=5, sticky="e", **pad)

        # sudden death
        ttk.Label(opt_frame, text="Sudden Death:").grid(column=0, row=6, sticky="w", **pad)
        self.sudden_death = tk.BooleanVar(value=False)
        ttk.Checkbutton(opt_frame, variable=self.sudden_death).grid(column=1, row=6, sticky="e", **pad)

        ttk.Button(self, text="Scan Songs & Generate YAML", command=self._run_scan).pack()

    def _add_slider(self, parent, label_text, row, var, min_val, max_val, pad):
        ttk.Label(parent, text=label_text).grid(column=0, row=row, sticky="w", **pad)

        container = ttk.Frame(parent)
        container.grid(column=1, row=row, sticky="e", **pad)

        # Displays the full, unclipped integer value to the right of the slider
        ttk.Label(container, textvariable=var, width=4, anchor="e").pack(side="right", padx=(6, 0))

        ttk.Scale(
            container,
            from_=min_val,
            to=max_val,
            orient="horizontal",
            length=130,
            variable=var,
            command=lambda val, v=var: v.set(round(float(val))),
        ).pack(side="left")

    def _browse_ch_dir(self):
        selected_folder = filedialog.askdirectory(title="Select Your Base Clone Hero Folder")
        if selected_folder:
            # Push the chosen path string into the Entry's StringVar
            self.ch_directory.set(selected_folder)


    def _run_scan(self):
        ch_dir_str = self.ch_directory.get().strip()
        if not ch_dir_str:
            messagebox.showerror("Error", "Please select your Clone Hero directory.")
            return

        root = Path(ch_dir_str)
        songs_dir = root / "PlayerData" / "Songs"

        ap_dir = None
        for folder in ("AP", "ap", "Archipelago", "archipelago", "Archi", "archi"):
            path = songs_dir / folder
            if path.is_dir():
                ap_dir = path
                break

        if not ap_dir:
            messagebox.showerror("Error", f"Archipelago playlist not found in {ch_dir_str}/PlayerData/Songs."
                                          f"\n\nPlease consult the setup guide for details on folder structure.")
            return

        tier_dirs = sorted(
            [folder for folder in ap_dir.iterdir() if folder.is_dir()],
            key=lambda p: p.name.lower()
        )
        if len(tier_dirs) < 2:
            messagebox.showerror("Not Enough Setlists", "You need at least 2 setlists in your Archipelago folder.")
            return

        song_library = {}
        local_manifest = {}
        song_count = 0

        for idx, tier_dir in enumerate(tier_dirs):
            tier_num = idx + 1
            if tier_num > 100: break # 100 is hard limit for ID calcs and just because who the hell will ever go this high

            tier_display = clean_tier_name(tier_dir.name)
            ini_files = sorted(tier_dir.rglob("song.ini"), key=lambda p: str(p.parent).lower())

            for song_idx, path in enumerate(ini_files, start=1):
                if song_idx > 100: break

                song_dir = path.parent
                meta = parse_song_ini(path)
                song_hash = compute_song_hash(song_dir)
                display = f"{meta['artist']} - {meta['name']} ({meta['charter']})"

                slot_key = f"Set {tier_num:02d} Song {song_idx:02d}"

                song_library[slot_key] = {
                    "name": display,
                    "hash": song_hash,
                    "setlist": idx,
                    "setlist_name": tier_display,
                }

                local_manifest[slot_key] = {
                    "name": display,
                    "hash": song_hash,
                    "setlist": idx,
                    "setlist_name": tier_display,
                    "folder_path": str(song_dir.resolve()),
                }
                song_count += 1

        if song_count == 0:
            messagebox.showerror("Error", "No songs in your Archipelago folder.")
            return

        player_name = self.plr_name.get().strip()
        yaml_data = {
            "name": player_name,
            "game": "Clone Hero",
            "Clone Hero": {
                "progression_balancing": 50,
                "accessibility": "full",
                "goal_type": self.goal_type.get(),
                "goal_songs_required": self.goal_songs_required.get(),
                "goal_stars_required": self.goal_stars_required.get(),
                "clear_check_stars": self.clear_stars.get(),
                "performance_check_stars": self.performance_stars.get(),
                "include_fc_checks": self.include_fc_checks.get(),
                "sudden_death": self.sudden_death.get(),
                "song_library": song_library,
            }
        }

        save_path = filedialog.asksaveasfilename(
            title="Save Archipelago Player YAML",
            initialfile=f"{player_name}_CloneHero.yaml",
            defaultextension=".yaml",
            filetypes=[("YAML files", "*.yaml"), ("All files", "*.*")]
        )
        if not save_path: return # user cancelled

        with open(save_path, "w", encoding="utf-8") as f:
            yaml.safe_dump(yaml_data, f, sort_keys=False, allow_unicode=True)

        manifest_path = ap_dir / "chap_manifest.json"
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(local_manifest, f, ensure_ascii=False, indent=2)

        messagebox.showinfo("Scan Successful", f"Scanned {song_count} songs in {len(tier_dirs)} setlists."
                                               f"Generated YAML saved to: {save_path}")

if __name__ == "__main__":
    app = CloneHeroYamlGenerator()
    app.mainloop()