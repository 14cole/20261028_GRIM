"""Names in plots stand there as they are written. Matplotlib takes what is between two dollar signs for a formula."""
import functools


def turn_formulas_off():
    """For all plots of the program. The numbers on the axes can still be formulas: Matplotlib writes powers of ten so."""
    from matplotlib import rcParams
    from matplotlib.axis import Tick

    rcParams["text.parse_math"] = False
    original = Tick.__init__

    @functools.wraps(original)
    def init(tick, *args, **kwargs):
        original(tick, *args, **kwargs)
        for label in (tick.label1, tick.label2):
            label.set_parse_math(True)
    Tick.__init__ = init


def plain_names(draw):
    """``draw`` without formulas in its own texts. Whoever calls it can still use some in others."""
    @functools.wraps(draw)
    def drawn(*args, **kwargs):
        import matplotlib

        with matplotlib.rc_context({"text.parse_math": False}):
            return draw(*args, **kwargs)
    return drawn


def escaped(text):
    """``text`` to draw with ``wrap=True`` and ``parse_math=True``.

    Where Matplotlib breaks lines itself, it looks for formulas whatever ``parse_math`` says.
    """
    return text.replace("$", r"\$")
