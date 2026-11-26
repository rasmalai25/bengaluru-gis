"""Native Windows viewer for one blinded assignment and reviewer workspace."""

import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import messagebox, ttk

import numpy as np
import rasterio
from rasterio.windows import Window

from ..provenance import sha256_file
from ..sampling.inputs import PhaseOne
from .records import LABELS, SUBTYPES, Ledger, RolePacket

COMPOSITES = {
    "Natural color": ("B4", "B3", "B2"),
    "NIR vegetation": ("B8", "B4", "B3"),
    "SWIR moisture": ("B11", "B8", "B4"),
}
PIXEL_M = 10
SIDE = 51
ENLARGE = 7
COLOR = {
    "bg": "#f3f6f4",
    "ink": "#162924",
    "muted": "#48615a",
    "teal": "#00695c",
    "line": "#c8d6d0",
}


class Imagery:
    def __init__(self, settings, packet):
        self.phase = PhaseOne.load(
            settings, settings.local(packet.document["phase1_manifest"]), verify=False
        )
        self.digest = {
            settings.local(row["path"]): row["sha256"] for row in self.phase.report["outputs"]
        }
        self.checked = set()

    def chip(self, row, year, mode):
        half = SIDE // 2
        x, y = int(row["x"] // PIXEL_M), int(row["y"] // PIXEL_M)
        left, bottom = x - half, y - half
        right, top = left + SIDE, bottom + SIDE
        arr = np.full((3, SIDE, SIDE), -9999, dtype="float32")
        bands = COMPOSITES[mode]
        for tile in self.phase.tiles.values():
            w, s, e, n = (int(coord // PIXEL_M) for coord in tile.bounds)
            a, b, c, d = max(left, w), max(bottom, s), min(right, e), min(top, n)
            if a >= c or b >= d:
                continue
            path = self.phase.files[year, tile.id]
            if path not in self.checked:
                if sha256_file(path) != self.digest[path]:
                    raise ValueError("Context raster checksum changed")
                self.checked.add(path)
            with rasterio.open(path) as source:
                window = Window(a - w, n - d, c - a, d - b)
                patch = source.read(
                    [source.descriptions.index(band) + 1 for band in bands], window=window
                )
            arr[:, top - d : top - b, a - left : c - left] = patch
        rgb = (np.sqrt(np.clip(np.moveaxis(arr, 0, -1) / 0.35, 0, 1)) * 255).astype("uint8")
        rgb[(arr == -9999).any(axis=0)] = [36, 47, 54]
        return rgb


class Workbench:
    def __init__(self, root, settings, packet, workspace, reviewer):
        self.root, self.settings, self.packet = root, settings, packet
        self.ledger = Ledger(packet, workspace, reviewer)
        self.imagery = Imagery(settings, packet)
        self.records = packet.document["rows"]
        self.latest = self.ledger.latest()
        self.drafts = self.ledger.latest_drafts()
        self.displayed = {}
        self.form_loaded = False
        self.i = next(
            (
                i
                for i, row in enumerate(self.records)
                if (row["site_id"], row["year"]) not in self.latest
            ),
            0,
        )
        self.values = {}
        self.preview = None
        root.title(f"Bengaluru historical imagery review · {packet.document['slot']}")
        root.geometry("1120x760")
        root.minsize(1040, 710)
        root.configure(background=COLOR["bg"])
        ttk.Style(root).configure("TFrame", background=COLOR["bg"])
        ttk.Style(root).configure("TLabel", background=COLOR["bg"], foreground=COLOR["ink"])
        top = ttk.Frame(root, padding=(22, 15, 22, 8))
        top.pack(fill="x")
        title = (
            "Training candidate review"
            if packet.document["track"] == "training"
            else "Independent reference review"
        )
        ttk.Label(top, text=title, font=("Segoe UI", 24, "bold")).pack(anchor="w")
        self.head = tk.StringVar(root)
        ttk.Label(top, textvariable=self.head, font=("Segoe UI", 10)).pack(anchor="w", pady=(3, 0))
        self.progress = ttk.Progressbar(
            top, maximum=len(self.records), mode="determinate", length=250
        )
        self.progress.pack(anchor="w", pady=(4, 0))
        actions = ttk.Frame(root, padding=(20, 0, 20, 8))
        actions.pack(fill="x")
        for text, fn in (
            ("Previous", lambda: self.go(-1)),
            ("Next", lambda: self.go(1)),
            ("Next unreviewed", self.pending),
            ("Find ID", self.find),
            ("Open Google Earth", self.open_viewer),
            ("Copy coordinates", self.copy),
        ):
            ttk.Button(actions, text=text, command=fn).pack(side="left", padx=2)
        self.search = ttk.Entry(actions, width=26)
        self.search.pack(side="left", padx=6)
        self.search.bind("<Return>", lambda _event: self.find())
        body = ttk.Frame(root, padding=(22, 2, 22, 4))
        body.pack(fill="both", expand=True)
        left = ttk.Frame(body)
        left.pack(side="left", anchor="n", padx=(0, 20))
        centerbar = ttk.Frame(left)
        centerbar.pack(fill="x")
        self.year = tk.StringVar(root)
        self.mode = tk.StringVar(root, value="Natural color")
        ttk.Label(centerbar, text="Context year").pack(side="left")
        date_combo = ttk.Combobox(
            centerbar, textvariable=self.year, values=settings.years, state="readonly", width=7
        )
        date_combo.pack(side="left", padx=(5, 10))
        modes = ttk.Combobox(
            centerbar, textvariable=self.mode, values=list(COMPOSITES), state="readonly", width=17
        )
        modes.pack(side="left")
        for control in (date_combo, modes):
            control.bind("<<ComboboxSelected>>", lambda _event: self.draw())
        self.canvas = tk.Canvas(
            left,
            width=SIDE * ENLARGE,
            height=SIDE * ENLARGE,
            highlightthickness=0,
            background="#243238",
        )
        self.canvas.pack(pady=(7, 4))
        ttk.Label(left, text="510 × 510 m · outline: assigned 10 m pixel").pack(anchor="w")
        ttk.Label(
            left,
            wraplength=358,
            text="Seasonal Copernicus Sentinel-2 context. The enlarged display keeps native pixel detail. Open historical imagery, choose the assigned year, and record the actual capture date.",
            justify="left",
        ).pack(anchor="w", pady=(7, 0))
        self.geo = tk.StringVar(root)
        ttk.Label(left, textvariable=self.geo, font=("Consolas", 9)).pack(anchor="w", pady=(8, 0))
        right = ttk.Frame(body)
        right.pack(side="left", fill="both", expand=True, anchor="n")
        right.columnconfigure(1, weight=1)
        form = (
            ("decision", "Decision", ("interpretable", "uncertain", "unusable")),
            ("class_code", "Class", tuple(f"{n}  {k}" for n, k in LABELS.items())),
            ("surface_subtype", "Bare/open subtype", SUBTYPES),
            ("confidence", "Confidence", ("low", "medium", "high")),
            ("mixed", "Mixed footprint", ("no", "yes")),
            ("ambiguity", "Unresolved ambiguity", ("no", "yes")),
            ("capture_date_start", "Image date from", ()),
            ("capture_date_end", "Image date to", ()),
            ("imagery_provider", "Imagery provider", ()),
            ("image_reference", "Evidence reference", ()),
            ("license_or_terms", "Terms or license", ()),
            ("resolution_m", "Evidence resolution (m)", ()),
            ("uncertainty_reason", "Uncertainty / exclusion reason", ()),
            ("interpretation", "Interpretation", ()),
        )
        for i, (key, label, choices) in enumerate(form):
            ttk.Label(right, text=label).grid(row=i, column=0, sticky="w", padx=(0, 14), pady=2)
            v = tk.StringVar(root)
            self.values[key] = v
            w = (
                ttk.Combobox(right, textvariable=v, values=["", *choices], state="readonly")
                if choices
                else ttk.Entry(right, textvariable=v)
            )
            w.grid(row=i, column=1, sticky="ew", pady=2)
        saves = ttk.Frame(right)
        saves.grid(row=len(form), column=0, columnspan=2, sticky="ew", pady=(12, 0))
        ttk.Button(saves, text="Save draft", command=self.save_draft).pack(side="left", padx=(0, 6))
        ttk.Button(saves, text="Submit review", command=self.submit).pack(side="left", padx=(0, 6))
        ttk.Button(saves, text="Export submissions", command=self.export).pack(side="left")
        self.note = tk.StringVar(root)
        ttk.Label(right, textvariable=self.note, wraplength=540).grid(
            row=len(form) + 1, column=0, columnspan=2, sticky="w", pady=(10, 0)
        )
        ttk.Label(
            right,
            text="Ctrl+S draft   ·   Ctrl+Enter submit   ·   Alt+←/→ navigate",
            wraplength=540,
        ).grid(row=len(form) + 2, column=0, columnspan=2, sticky="w", pady=(8, 0))
        for keys, action in (
            ("<Control-s>", self.save_draft),
            ("<Control-Return>", self.submit),
            ("<Alt-Left>", lambda: self.go(-1)),
            ("<Alt-Right>", lambda: self.go(1)),
        ):
            root.bind(keys, lambda _event, run=action: (run(), "break")[1])
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.show(self.i)

    @property
    def site(self):
        return self.records[self.i]

    def show(self, i):
        if self.form_loaded:
            self.save_draft()
        self.i = i % len(self.records)
        row = self.site
        self.year.set(str(row["year"]))
        key = row["site_id"], row["year"]
        submitted = self.latest.get(key)
        draft = self.drafts.get(key)
        saved = draft["content"] if draft is not None else submitted or {}
        self.head.set(
            f"{self.packet.document['slot']}  •  {row['site_id']}  •  Assigned year {row['year']}   |   "
            f"{len(self.latest):,}/{len(self.records):,} reviewed  ·  {self.i + 1:,} of {len(self.records):,}"
        )
        self.geo.set(
            f"{row['lat']:.7f}, {row['lon']:.7f}\nUTM 43N  {row['x']:.0f} E  {row['y']:.0f} N"
        )
        self.progress["value"] = len(self.latest)
        for name, var in self.values.items():
            value = saved.get(name, "no" if name in {"mixed", "ambiguity"} else "")
            if name == "class_code" and value:
                value = f"{value}  {LABELS[int(value)]}"
            var.set(value)
        if draft is not None:
            note = f"Draft {draft['draft_revision']} saved locally."
            if submitted:
                note += f" Submitted revision {submitted['revision']} remains on record."
        elif submitted:
            note = f"Submitted revision {submitted['revision']}."
        else:
            note = "Awaiting independent review."
        self.note.set(note)
        self.displayed = self.form_values()
        self.form_loaded = True
        self.draw()

    def draw(self):
        pixels = self.imagery.chip(self.site, int(self.year.get()), self.mode.get())
        size = SIDE * ENLARGE
        rgb = np.repeat(np.repeat(pixels, ENLARGE, axis=0), ENLARGE, axis=1)
        ppm = f"P6\n{size} {size}\n255\n".encode("ascii") + rgb.tobytes()
        self.preview = tk.PhotoImage(master=self.root, data=ppm, format="PPM")
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor="nw", image=self.preview)
        p = (SIDE // 2) * ENLARGE
        self.canvas.create_rectangle(p, p, p + ENLARGE, p + ENLARGE, outline="#ffffff", width=2)
        self.canvas.create_rectangle(
            p - 1, p - 1, p + ENLARGE + 1, p + ENLARGE + 1, outline="#052d29", width=1
        )

    def go(self, d):
        self.show(self.i + d)

    def pending(self):
        for j in range(1, len(self.records) + 1):
            i = (self.i + j) % len(self.records)
            record = self.records[i]
            if (record["site_id"], record["year"]) not in self.latest:
                self.show(i)
                return
        self.note.set("All assigned rows have saved reviews.")

    def find(self):
        key = self.search.get().strip().lower()
        if not key:
            return
        matches = [
            i
            for i, record in enumerate(self.records)
            if key in f"{record['site_id']} {record['year']}".lower()
        ]
        if matches:
            self.show(next((i for i in matches if i > self.i), matches[0]))
        else:
            self.note.set("No assigned candidate matches that ID or year.")

    def copy(self):
        self.root.clipboard_clear()
        self.root.clipboard_append(f"{self.site['lat']:.8f}, {self.site['lon']:.8f}")
        self.note.set("Coordinates copied.")

    def open_viewer(self):
        row = self.site
        webbrowser.open(f"https://earth.google.com/web/search/{row['lat']:.8f},{row['lon']:.8f}")
        self.note.set(
            f"Choose historical imagery for {row['year']} in Google Earth, then record the displayed capture date."
        )

    def form_values(self):
        values = {key: var.get().strip() for key, var in self.values.items()}
        values["class_code"] = values["class_code"].split(" ")[0]
        return values

    def save_draft(self):
        values = self.form_values()
        if values == self.displayed:
            return
        self.ledger.save_draft(self.site["site_id"], self.site["year"], values)
        self.drafts = self.ledger.latest_drafts()
        self.displayed = values
        self.note.set(
            "Draft saved locally. Submit the review when the evidence fields are complete."
        )

    def submit(self):
        try:
            result = self.form_values()
            self.save_draft()
            self.ledger.submit(self.site["site_id"], self.site["year"], result)
            self.latest = self.ledger.latest()
            self.drafts = self.ledger.latest_drafts()
            self.show(self.i)
        except ValueError as exc:
            messagebox.showwarning("Review needs attention", str(exc), parent=self.root)

    def export(self):
        self.save_draft()
        path = self.ledger.export(self.settings)
        self.note.set(f"Exported your checksummed submission: {path}")

    def close(self):
        self.save_draft()
        self.root.destroy()


def launch(settings, assignment: Path, workspace: Path, reviewer, *, smoke=False):
    packet = RolePacket.load(settings, assignment)
    root = tk.Tk()
    try:
        app = Workbench(root, settings, packet, workspace, reviewer)
        if smoke:
            root.update()
            app.go(1)
            app.mode.set("SWIR moisture")
            app.year.set(str(next(year for year in settings.years if year != app.site["year"])))
            app.draw()
            root.update()
            return {
                "state": "PENDING_HUMAN_REVIEW",
                "tested_real_context": True,
                "review_rows_added": 0,
                "track": packet.document["track"],
                "assigned": len(app.records),
                "resumed_existing_reviews": len(app.latest),
            }
        root.mainloop()
        return {"state": "CLOSED", "track": packet.document["track"]}
    finally:
        try:
            if root.winfo_exists():
                root.destroy()
        except tk.TclError:
            # Closing the window can destroy the Tcl application before mainloop returns.
            pass
