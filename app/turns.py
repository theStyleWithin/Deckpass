"""Which way a piece of furniture points. Plain numbers, so the save rules can use them too."""
FACES = ((0, 1), (1, 0), (0, -1), (-1, 0))      # a quarter turn at a time: front, right, back, left


def facing(x, left=80, right=560):
    """Which way a piece's front points: away from a side wall it stands by, else towards the door."""
    return (1, 0) if x < left else (-1, 0) if x > right else (0, 1)


def turn_of(piece, left=80, right=560):
    """Which way a piece points, 0 to 3. One never turned faces into the room."""
    turn = piece.get("turn")
    return turn if turn is not None else FACES.index(facing(piece.get("x", 320), left, right))
