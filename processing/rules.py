from collections import deque

class Hysteresis:
    """Passe à ON au-dessus de `high`, repasse à OFF sous `low`."""
    def __init__(self, high, low):
        self.high, self.low, self.on = high, low, False

    def update(self, v):
        if not self.on and v > self.high:
            self.on = True
        elif self.on and v < self.low:
            self.on = False
        return self.on

class Rule:
    """Alarme si la condition (avec hystérésis) est vraie sur k des n dernières fenêtres."""
    def __init__(self, high, low, k=3, n=5):
        self.h = Hysteresis(high, low)
        self.win = deque(maxlen=n)
        self.k = k

    def update(self, v):
        self.win.append(self.h.update(v))
        return sum(self.win) >= self.k