"""Measurements to stitch counts, using percentages of the body stitch count.

The percentages are a starting point. Check them against a published
round-yoke pattern before relying on them.
"""

from __future__ import annotations

from .models import DesignRequest, StitchCounts

NECK_SHARE = 0.40
UPPER_SLEEVE_SHARE = 1 / 3
WRIST_SHARE = 0.20
UNDERARM_SHARE = 0.08


def _even(x: float) -> int:
    return 2 * round(x / 2)


def stitch_counts(req: DesignRequest) -> StitchCounts:
    body = _even((req.chest_cm + req.ease_cm) * req.gauge.sts / 10)
    underarm = max(2, _even(body * UNDERARM_SHARE))
    upper_sleeve = _even(body * UPPER_SLEEVE_SHARE)
    sleeve_on_hold = upper_sleeve - underarm
    front_and_back = body - 2 * underarm
    return StitchCounts(
        body=body,
        neck=_even(body * NECK_SHARE),
        upper_sleeve=upper_sleeve,
        wrist=_even(body * WRIST_SHARE),
        underarm=underarm,
        sleeve_on_hold=sleeve_on_hold,
        yoke_end=front_and_back + 2 * sleeve_on_hold,
    )
