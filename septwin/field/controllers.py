"""Local loop controllers and valve actuators that belong to the plant, not the twin."""
import math


class PI:
    """Positional PI controller with conditional-integration anti-windup.

    Output rises when the measurement is above setpoint (used for level, interface
    and pressure, which all open their outlet valve on a high reading).
    """

    def __init__(self, kc: float, ti: float, sp: float, bias: float,
                 umin: float = 0.0, umax: float = 1.0):
        self.kc, self.ti, self.sp, self.bias = kc, ti, sp, bias
        self.umin, self.umax = umin, umax
        self.integral = 0.0
        self.output = bias

    def update(self, pv: float, dt: float) -> float:
        e = pv - self.sp
        u = self.bias + self.kc * (e + self.integral / self.ti)
        pushing_high = u >= self.umax and e > 0
        pushing_low = u <= self.umin and e < 0
        if not (pushing_high or pushing_low):
            self.integral += e * dt
            u = self.bias + self.kc * (e + self.integral / self.ti)
        self.output = min(max(u, self.umin), self.umax)
        return self.output


class Valve:
    """First-order actuator. Modes: healthy, stuck (frozen), sluggish (slow with stiction)."""

    def __init__(self, position: float, tau_s: float):
        self.position = position
        self.command = position
        self.tau_s = tau_s
        self.mode = "healthy"
        self.sluggish_tau_s = 300.0
        self.stiction = 0.0

    def step(self, dt: float) -> float:
        if self.mode == "stuck":
            return self.position
        tau = self.tau_s
        err = self.command - self.position
        if self.mode == "sluggish":
            tau = self.sluggish_tau_s
            if abs(err) < self.stiction:
                return self.position
        self.position += err * (1.0 - math.exp(-dt / tau))
        self.position = min(max(self.position, 0.0), 1.0)
        return self.position
