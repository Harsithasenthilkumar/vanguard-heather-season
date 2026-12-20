"""What the website may offer: styles, level rules and motif names, straight from the engine,
so the two can never disagree."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from . import motifs, sizes
from .drop import CUSTOM_FIELDS, NECKLINES, PLACEMENTS
from .models import LEVELS
from .styles import NECKS, STYLES


def options() -> dict[str, Any]:
    return {
        "styles": [
            {"key": key, "label": s.label, "group": s.group, "default_ease_cm": s.default_ease_cm,
             "cropped": s.cropped, "neck": s.neck, "hem": s.hem, "cuff": s.cuff, "sleeve": s.sleeve}
            for key, s in STYLES.items()
        ],
        "levels": {name: asdict(rules) for name, rules in LEVELS.items()},
        "motifs": [name for name in motifs.library() if name != motifs.BORDER_NAME],
        "garments": {
            "yoke": "Round yoke: knitted in one piece from the top down, colourwork around the shoulders",
            "drop": "Drop shoulder: four flat pieces sewn together, design stitched on anywhere",
        },
        "yoke_necks": list(NECKS),
        "necklines": {key: {"label": n.label, "groups": list(n.groups)} for key, n in NECKLINES.items()},
        "placements": PLACEMENTS,
        "sizes": {group: [{"key": s.key, "label": s.label, "chest_cm": s.chest} for s in chart]
                  for group, chart in sizes.CHARTS.items()},
        "custom_measurements": {key: {"min": low, "max": high} for key, (low, high) in CUSTOM_FIELDS.items()},
        "yoke_min_chest_cm": 45,
    }
