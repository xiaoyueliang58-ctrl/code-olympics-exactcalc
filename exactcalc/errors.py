"""Error type for ExactCalc.

Every user-input failure raises CalcError (and only CalcError), so
callers can catch one exception type and show a friendly message.
"""


class CalcError(Exception):
    """A calculation error, optionally located in the source text."""

    def __init__(self, message, pos=None, source=None):
        super().__init__(message)
        self.message = message
        self.pos = pos
        self.source = source

    def render(self):
        """Message plus, when known, the source line and a caret."""
        if self.source is None or self.pos is None:
            return self.message
        pos = max(0, min(self.pos, len(self.source)))
        return f"{self.message}\n{self.source}\n{' ' * pos}^"

    __str__ = render
