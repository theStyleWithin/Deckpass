"""The choices that make up a little figure, as plain numbers.

Kept apart from the drawing so the passing helper can read and check them without it.
"""
# in the order they are offered: (key, title, how many)
CHOICES = (("skin", "SKIN", 6), ("hair", "HAIR", 6), ("colour", "HAIR COLOUR", 8), ("eyes", "EYES", 4),
           ("top", "TOP", 8), ("legs", "LEGS", 8), ("hat", "EXTRA", 5))


def clean(value):
    """A complete look, or None. Only small whole numbers get through."""
    if not isinstance(value, dict):
        return None
    look = {}
    for key, _, count in CHOICES:
        v = value.get(key)
        if type(v) is not int or not 0 <= v < count:
            return None
        look[key] = v
    return look
