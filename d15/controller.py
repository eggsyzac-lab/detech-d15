"""D15-01 transition functions. Hold and all outputs are registered."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Inputs:
    valid: int
    age_ms: int
    temp_dC: int
    B: int
    H: int
    D: int
    N: int
    Q: int
    cap_uJ: int
    base_uJ: int

    def __post_init__(self):
        for value, width in zip((self.valid, self.age_ms, self.B, self.H, self.D,
                                 self.N, self.Q, self.cap_uJ, self.base_uJ),
                                (1, 8, 16, 16, 32, 8, 16, 16, 16)):
            _unsigned(value, width)
        if type(self.temp_dC) is not int or not -32768 <= self.temp_dC <= 32767:
            raise ValueError('temp_dC must fit signed 16 bits')


@dataclass(frozen=True)
class State:
    grant: int = 0
    hold: int = 1
    cool: int = 0
    reduce: int = 1
    fault: int = 0
    infeasible: int = 0
    over: int = 0

    def __post_init__(self):
        _unsigned(self.grant, 16)
        _unsigned(self.cool, 3)
        for value in (self.hold, self.reduce, self.fault, self.infeasible, self.over):
            _unsigned(value, 1)
        if self.cool and not self.hold:
            raise ValueError('RUN requires a clear recovery counter')


def _unsigned(n, width):
    if type(n) is not int or not 0 <= n < 1 << width:
        raise ValueError(f'{n!r} must fit unsigned {width} bits')
    return n


def reference(state, inputs, *, tick=1, rst_n=1):
    """Unbounded arithmetic formulation using the slack in the whole window."""
    _unsigned(tick, 1)
    _unsigned(rst_n, 1)
    if not rst_n:
        return State()
    if not tick:
        return state
    x = inputs
    if (not x.valid or x.age_ms > 2 or x.H > x.B or x.N == 0
            or not 1 <= x.cap_uJ <= 20000):
        return State(fault=1)
    streak = state.cool + 1 if state.hold and x.temp_dC <= 750 else 0
    held = x.temp_dC >= 800 or (bool(state.hold) and streak < 8)
    service = x.B - x.H
    slack = x.N * service - x.D
    remaining = x.cap_uJ - x.base_uJ
    reduce = held or slack < 0 or remaining < 0
    # S - min(D, ceil(3S/4)) = max(S-D, floor(S/4)).
    free = max(service - x.D, service // 4)
    grant = 0 if reduce else min(x.Q, free, slack, remaining // 8)
    return State(grant, int(held), streak if held else 0, int(reduce),
                 0, int(slack < 0), int(remaining < 0))


def fixed(state, inputs, *, tick=1, rst_n=1):
    """Width-checked datapath. Overflow raises instead of silently wrapping."""
    _unsigned(tick, 1)
    _unsigned(rst_n, 1)
    if rst_n == 0:
        return State()
    if tick == 0:
        return state
    x = inputs
    if (x.valid == 0 or x.age_ms >= 3 or x.B < x.H or not x.N
            or x.cap_uJ == 0 or x.cap_uJ > 20000):
        return State(fault=1)
    hold, cool = state.hold, 0
    if x.temp_dC >= 800:
        hold = 1
    elif hold and x.temp_dC <= 750:
        if state.cool == 7:
            hold = 0
        else:
            cool = _unsigned(state.cool + 1, 3)
    s = _unsigned(x.B - x.H, 16)
    numerator = _unsigned((s << 1) + s + 3, 18)
    floor = min(x.D, numerator >> 2)
    capacity = _unsigned(x.N * s, 24)
    later = _unsigned(capacity - s, 24)
    required = _unsigned(x.D - later if x.D > later else 0, 32)
    reserve = min(s, max(floor, required))
    infeasible = int(x.D > capacity)
    over = int(x.base_uJ > x.cap_uJ)
    surplus = _unsigned(x.cap_uJ - x.base_uJ if not over else 0, 16)
    reduce = hold | infeasible | over
    grant = 0 if reduce else min(x.Q, s - reserve, surplus >> 3)
    return State(grant, hold, cool, reduce, 0, infeasible, over)
