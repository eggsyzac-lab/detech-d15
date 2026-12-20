"""Heat equations in watts, seconds, kelvin per watt and joules per kelvin."""
from math import exp, isfinite


def one(T, P, Tin, R, C, dt):
    """Exact solution for piecewise-constant power."""
    if not all(map(isfinite, (T, P, Tin, R, C, dt))) or min(R, C) <= 0 or dt < 0:
        raise ValueError('invalid one-node parameters')
    equilibrium = Tin + P * R
    return equilibrium + (T - equilibrium) * exp(-dt / (R * C))


def two(Tj, Ts, Pj, Ps, Tin, Rjs, Rsa, Cj, Cs, dt):
    """Simultaneous Euler step with a conservative monotone stability bound."""
    if (not all(map(isfinite, (Tj, Ts, Pj, Ps, Tin, Rjs, Rsa, Cj, Cs, dt)))
            or min(Rjs, Rsa, Cj, Cs) <= 0 or dt < 0
            or dt > min(Rjs*Cj, Cs/(1/Rjs + 1/Rsa))):
        raise ValueError('invalid or unstable two-node step')
    flow = (Tj - Ts) / Rjs
    exhaust = (Ts - Tin) / Rsa
    return (Tj + (Pj - flow) * dt / Cj, Ts + (Ps + flow - exhaust) * dt / Cs)
