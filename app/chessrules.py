"""Chess: the rules in full, and the cat girl's head for it.

A position is never changed, only followed by another, so the thinking can run alongside the game.
Squares count 0 to 63 from the top left as white sees it. White pieces are capitals.
"""
import random
import time

START = "rnbqkbnr" "pppppppp" + "." * 32 + "PPPPPPPP" "RNBQKBNR"
KNIGHT = ((1, 2), (2, 1), (2, -1), (1, -2), (-1, -2), (-2, -1), (-2, 1), (-1, 2))
KING = ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1))
ROOK = ((1, 0), (-1, 0), (0, 1), (0, -1))
BISHOP = ((1, 1), (1, -1), (-1, 1), (-1, -1))
RAYS = {"r": ROOK, "b": BISHOP, "q": ROOK + BISHOP}


def _steps(moves):
    return [[(r + dr) * 8 + c + dc for dc, dr in moves if 0 <= r + dr < 8 and 0 <= c + dc < 8]
            for r in range(8) for c in range(8)]


def _rays():
    out = {}
    for kind, ways in RAYS.items():
        out[kind] = []
        for sq in range(64):
            r, c = divmod(sq, 8)
            lines = []
            for dc, dr in ways:
                line, x, y = [], c + dc, r + dr
                while 0 <= x < 8 and 0 <= y < 8:
                    line.append(y * 8 + x)
                    x, y = x + dc, y + dr
                if line:
                    lines.append(line)
            out[kind].append(lines)
    return out


HOPS, AROUND, LINES = _steps(KNIGHT), _steps(KING), _rays()
# which castling right is lost when something leaves or lands on a square
TOUCH = {60: "KQ", 63: "K", 56: "Q", 4: "kq", 7: "k", 0: "q"}
CASTLES = {"K": (60, 62, (61, 62), 63, 61), "Q": (60, 58, (59, 58, 57), 56, 59),
           "k": (4, 6, (5, 6), 7, 5), "q": (4, 2, (3, 2, 1), 0, 3)}


def mine(piece, white):
    return piece != "." and piece.isupper() == white


class Position:
    __slots__ = ("board", "white", "rights", "passing", "quiet")

    def __init__(self, board=START, white=True, rights="KQkq", passing=None, quiet=0):
        self.board, self.white, self.rights, self.passing, self.quiet = board, white, rights, passing, quiet

    def key(self):
        return self.board, self.white, self.rights, self.passing

    def attacked(self, sq, by_white):
        b = self.board
        row, col = divmod(sq, 8)
        up = row + (1 if by_white else -1)          # where an attacking pawn would stand
        if 0 <= up < 8:
            pawn = "P" if by_white else "p"
            if col > 0 and b[up * 8 + col - 1] == pawn or col < 7 and b[up * 8 + col + 1] == pawn:
                return True
        knight, king = ("N", "K") if by_white else ("n", "k")
        if any(b[t] == knight for t in HOPS[sq]) or any(b[t] == king for t in AROUND[sq]):
            return True
        for kind, pair in (("r", "RQ" if by_white else "rq"), ("b", "BQ" if by_white else "bq")):
            for line in LINES[kind][sq]:
                for t in line:
                    if b[t] != ".":
                        if b[t] in pair:
                            return True
                        break
        return False

    def king(self, white):
        return self.board.index("K" if white else "k")

    def in_check(self):
        return self.attacked(self.king(self.white), not self.white)

    def pseudo(self):
        """(from, to, promotion) for every move, not yet asking whether it leaves the king open."""
        b, white = self.board, self.white
        for sq, piece in enumerate(b):
            if not mine(piece, white):
                continue
            kind = piece.lower()
            if kind == "p":
                row, col = divmod(sq, 8)
                ahead = -8 if white else 8
                targets = []
                if b[sq + ahead] == ".":
                    targets.append(sq + ahead)
                    if row == (6 if white else 1) and b[sq + 2 * ahead] == ".":
                        targets.append(sq + 2 * ahead)
                for side in (-1, 1):
                    if 0 <= col + side < 8:
                        t = sq + ahead + side
                        if mine(b[t], not white) or t == self.passing:
                            targets.append(t)
                for t in targets:
                    if t < 8 or t > 55:
                        for new in "qrbn":
                            yield sq, t, new
                    else:
                        yield sq, t, ""
            elif kind in "nk":
                for t in (HOPS if kind == "n" else AROUND)[sq]:
                    if not mine(b[t], white):
                        yield sq, t, ""
            else:
                for line in LINES[kind][sq]:
                    for t in line:
                        if mine(b[t], white):
                            break
                        yield sq, t, ""
                        if b[t] != ".":
                            break
        for right, (home, to, between, rook, over) in CASTLES.items():
            if (right in self.rights and right.isupper() == white and b[home] == ("K" if white else "k")
                    and b[rook] == ("R" if white else "r") and all(b[t] == "." for t in between)
                    and not self.attacked(home, not white) and not self.attacked(over, not white)):
                yield home, to, ""

    def play(self, move):
        a, t, new = move
        b = list(self.board)
        piece, taken = b[a], b[t]
        b[a] = "."
        passing = None
        if piece in "Pp":
            if t == self.passing:
                b[t + (8 if self.white else -8)] = "."
                taken = "p"
            if abs(t - a) == 16:
                passing = (a + t) // 2
            if new:
                piece = new.upper() if self.white else new
        b[t] = piece
        if piece in "Kk" and abs(t - a) == 2:       # castling brings the rook across
            rook, over = (a + 3, a + 1) if t > a else (a - 4, a - 1)
            b[over], b[rook] = b[rook], "."
        rights = self.rights
        for lost in (TOUCH.get(a, ""), TOUCH.get(t, "")):
            for r in lost:
                rights = rights.replace(r, "")
        quiet = 0 if piece in "Pp" or taken != "." else self.quiet + 1
        return Position("".join(b), not self.white, rights, passing, quiet)

    def moves(self):
        out = []
        for move in self.pseudo():
            after = self.play(move)
            if not after.attacked(after.king(self.white), after.white):
                out.append(move)
        return out

    def thin(self):
        """Too little left on the board for anyone to force mate."""
        rest = [(p, sq) for sq, p in enumerate(self.board) if p not in ".Kk"]
        if len(rest) <= 1:
            return not rest or rest[0][0] in "NnBb"
        return all(p in "Bb" for p, _ in rest) and len({(sq // 8 + sq) % 2 for _, sq in rest}) == 1


class Game:
    def __init__(self):
        self.positions, self.history = [Position()], []

    @property
    def now(self):
        return self.positions[-1]

    def play(self, move):
        self.history.append((move, self.now.board[move[0]], self.now.board[move[1]]))
        self.positions.append(self.now.play(move))

    def undo(self, plies):
        for _ in range(min(plies, len(self.history))):
            self.positions.pop()
            self.history.pop()

    def taken(self, white):
        """The pieces of that colour no longer on the board."""
        have = list(self.now.board)
        gone = []
        for p in START:
            if p != "." and p.isupper() == white:
                if p in have:
                    have.remove(p)
                else:
                    gone.append(p)
        return gone

    def result(self):
        """None while it goes on, else "mate", "stalemate", "fifty", "again" or "thin"."""
        now = self.now
        if not now.moves():
            return "mate" if now.in_check() else "stalemate"
        if now.quiet >= 100:
            return "fifty"
        if sum(p.key() == now.key() for p in self.positions) >= 3:
            return "again"
        return "thin" if now.thin() else None


# ---- thinking -------------------------------------------------------------
WORTH = {"p": 100, "n": 315, "b": 330, "r": 500, "q": 900, "k": 0}


def _place(kind, row, col, late):
    """What a square is worth to a piece: the centre, pawns going forward, a king kept home."""
    middle = 3.5 - max(abs(row - 3.5), abs(col - 3.5))
    if kind == "p":
        return (6 - row) * (14 if late else 6) + (12 if col in (3, 4) and row in (3, 4) else 0)
    if kind in "nb":
        return middle * 12 - (14 if row == 7 else 0)
    if kind == "k":
        return middle * 14 if late else (24 if row == 7 and col in (1, 2, 6) else 0) - (7 - row) * 14
    return middle * (4 if kind == "q" else 1) + (18 if kind == "r" and row == 1 else 0)


PLACE = {late: {kind: [_place(kind, *divmod(sq, 8), late) for sq in range(64)] for kind in WORTH} for late in (False, True)}


def score(pos):
    """How good it is for whoever is to move."""
    late = sum(WORTH[p.lower()] for p in pos.board if p not in ".Pp") < 2600
    table, total = PLACE[late], 0
    for sq, p in enumerate(pos.board):
        if p == ".":
            continue
        if p.isupper():
            total += WORTH[p.lower()] + table[p.lower()][sq]
        else:
            total -= WORTH[p] + table[p][sq ^ 56]
    return total if pos.white else -total


class _Out(Exception):
    pass


class Thinker:
    def __init__(self, seconds, deepest):
        self.until, self.deepest, self.stop = time.monotonic() + seconds, deepest, False

    def ordered(self, pos, moves):
        b = pos.board

        def keen(m):
            taken = b[m[1]]
            return (10 * WORTH[taken.lower()] - WORTH[b[m[0]].lower()] if taken != "." else 0) + (800 if m[2] == "q" else 0)

        return sorted(moves, key=keen, reverse=True)

    def settle(self, pos, alpha, beta, depth=0):
        """Follow the captures out, so that nobody stops counting mid-swap."""
        stand = score(pos)
        if stand >= beta or depth >= 4:
            return stand
        alpha = max(alpha, stand)
        for m in self.ordered(pos, [m for m in pos.pseudo() if pos.board[m[1]] != "." and m[2] in ("", "q")]):
            after = pos.play(m)
            if after.attacked(after.king(pos.white), after.white):
                continue
            got = -self.settle(after, -beta, -alpha, depth + 1)
            if got >= beta:
                return got
            alpha = max(alpha, got)
        return alpha

    def search(self, pos, depth, alpha, beta, ply, seen):
        if self.stop or time.monotonic() > self.until:
            raise _Out
        if pos.quiet >= 100 or pos.key() in seen:
            return 0
        if depth <= 0:
            return self.settle(pos, alpha, beta)
        any_move = False
        for m in self.ordered(pos, pos.pseudo()):
            after = pos.play(m)
            if after.attacked(after.king(pos.white), after.white):
                continue
            any_move = True
            got = -self.search(after, depth - 1, -beta, -alpha, ply + 1, seen)
            if got >= beta:
                return got
            alpha = max(alpha, got)
        if not any_move:
            return ply - 100000 if pos.in_check() else 0
        return alpha

    def best(self, pos, seen=frozenset(), slack=0, rng=random):
        """A move for this position. slack lets a gentle player take a move nearly as good."""
        moves = self.ordered(pos, pos.moves())
        if not moves:
            return None
        rng.shuffle(moves)
        moves = self.ordered(pos, moves)
        chosen = moves[0]
        for depth in range(1, self.deepest + 1):
            found = []
            try:
                top = -10 ** 9
                for m in moves:
                    got = -self.search(pos.play(m), depth - 1, -10 ** 9, -(top - slack - 1), 1, seen)
                    top = max(top, got)
                    found.append((got, m))
            except _Out:
                break
            found.sort(key=lambda f: -f[0])
            close = [m for got, m in found if got >= found[0][0] - slack]
            chosen = rng.choice(close)
            moves = [m for _, m in found]
            if found[0][0] > 90000:
                break
        return chosen


LEVELS = {"GENTLE": (1.0, 2, 90), "SHARP": (2.0, 4, 0)}        # seconds, depth, slack
