"""Temperature-controlled randomization of sketch parameters.

Each :class:`Param` has a wide distribution (by default derived from its
bounds or choices, or set with ``Param(..., random=...)``). At temperature
``t`` and a given seed, each unlocked parameter:

* changes at all with probability ``t``, and
* moves from its anchor (the value set by hand) a fraction ``t`` of the way
  toward a sample of its distribution (dropdowns and checkboxes take the
  sampled option outright).

The dice are drawn per seed and per parameter name, independently of the
temperature, so raising the temperature on one seed brings in more
parameters and pushes them further along the same directions, rather than
reshuffling everything.
"""

from __future__ import annotations

import math
import zlib
from typing import TYPE_CHECKING, Any, Callable, Iterable, Mapping

import numpy as np

if TYPE_CHECKING:
    from .sketch_class import Param


class Range:
    """Distribution over ``lo..hi`` for a numeric :class:`Param`, uniform or (with
    ``log=True``, for sizes and scales) log-uniform, so halving and doubling are
    equally likely."""

    def __init__(self, lo: float, hi: float, *, log: bool = False):
        if log and (lo <= 0 or hi <= 0):
            raise ValueError("log ranges need positive bounds")
        self.lo, self.hi, self.log = lo, hi, log

    def sample(self, u: float) -> float:
        if self.log:
            return math.exp(math.log(self.lo) + u * (math.log(self.hi) - math.log(self.lo)))
        return self.lo + u * (self.hi - self.lo)

    def describe(self) -> str:
        kind = "log-uniform" if self.log else "uniform"
        return f"{kind} between {self.lo:g} and {self.hi:g}"


class Custom:
    """Arbitrary randomization: ``fn(rng, anchor, temperature) -> value``."""

    def __init__(self, fn: Callable[[np.random.Generator, Any, float], Any], description: str = ""):
        self.fn = fn
        self.description = description

    def describe(self) -> str:
        return self.description or "custom"


RandomSpec = bool | Range | Custom | Iterable[Any]


def distribution(param: Param) -> Range | Custom | list | None:
    """The distribution a param is randomized from at temperature 1, or None
    if it is never randomized."""
    spec = param.random
    if spec is False:
        return None
    if isinstance(spec, (Range, Custom)):
        return spec
    if spec is not True:  # a list of options
        return list(spec)
    if param.choices is not None:
        return list(param.choices)
    if param.type is bool:
        return [False, True]
    if param.type in (int, float) and param.min is not None and param.max is not None:
        return Range(param.min, param.max)
    return None  # unbounded numbers, free text and colors


def describe(param: Param) -> str:
    """Human-readable distribution, for tooltips."""
    dist = distribution(param)
    if dist is None:
        return "never randomized"
    if isinstance(dist, list):
        if param.type is bool:
            return "on or off, 50/50"
        return "one of " + ", ".join(str(v) for v in dist)
    return dist.describe()


def randomize(
    params: Mapping[str, Param],
    anchors: Mapping[str, Any],
    seed: int,
    temperature: float,
    locked: Iterable[str] = (),
) -> dict[str, Any]:
    """New values for ``params`` at this seed and temperature, from their
    anchors. Locked and non-random params keep their anchor."""
    locked = set(locked)
    out = {}
    for name, param in params.items():
        anchor = anchors.get(name, param.value)
        out[name] = anchor
        dist = distribution(param)
        if dist is None or name in locked or temperature <= 0:
            continue
        # Dice per seed and name, whatever the temperature or other params.
        rng = np.random.default_rng([seed & 0xFFFFFFFF, zlib.crc32(name.encode())])
        touch, u = rng.uniform(), rng.uniform()
        if touch >= temperature:
            continue
        if isinstance(dist, Custom):
            value = dist.fn(rng, anchor, temperature)
        elif isinstance(dist, list):
            value = dist[min(int(u * len(dist)), len(dist) - 1)]
        else:
            target = dist.sample(u)
            if dist.log and anchor > 0:
                value = math.exp(math.log(anchor) + temperature * (math.log(target) - math.log(anchor)))
            else:
                value = anchor + temperature * (target - anchor)
            if param.step:
                value = round(value / param.step) * param.step
            if param.min is not None:
                value = max(param.min, value)
            if param.max is not None:
                value = min(param.max, value)
            value = int(round(value)) if param.type is int else round(float(value), 10)
        out[name] = value
    return out
