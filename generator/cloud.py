"""Scatter any number of logos at random but evenly, with no clumps, holes or overlaps.

The same logos and the same shuffle number always land in the same places, so the page only changes when you change it.
"""
import math
import random
from functools import lru_cache

W = 808     # almost the whole sheet. The height grows with the number of logos
SIZE = 44   # usual logo
SPACE = 74  # usual distance from one logo to the next
GAP = 12    # least space between two logos


def apart(dx, dy):
    """Distance that suits rounded squares: they need more room diagonally than circles would."""
    return (dx ** 4 + dy ** 4) ** 0.25


@lru_cache
def pack(sizes, shuffle=1):
    """Return ([(x, y, size)], height). sizes are relative, such as 1 and 1.35."""
    rng = random.Random(shuffle)
    real = [SIZE * s * (0.92 + 0.16 * rng.random()) for s in sizes]
    height = max(80, math.ceil(sum((s + SPACE - SIZE) ** 2 for s in real) / W / 20) * 20)
    inset = [s / 2 + 26 * rng.random() for s in real]  # each keeps its own distance from the edges, so none looks ruled
    while True:
        points = [[W * rng.random(), height * rng.random()] for _ in real]
        spread(points, real, inset, height)
        for p in points:  # even spacing alone looks like a grid, so nudge each one
            p[0] += rng.uniform(-9, 9)
            p[1] += rng.uniform(-9, 9)
        if settle(points, real, inset, height):
            return [(x, y, s) for (x, y), s in zip(points, real)], height
        height += 20


def spread(points, sizes, inset, height, steps=140):
    """Let neighbours and edges push each logo away until the space is shared out."""
    for step in range(steps):
        force = 0.32 * (1 - step / steps) + 0.04
        moves = [[0.0, 0.0] for _ in points]
        for i, p in enumerate(points):
            for j in range(i):
                dx, dy = p[0] - points[j][0], p[1] - points[j][1]
                reach = ((sizes[i] + sizes[j]) / 2 + SPACE - SIZE) * 1.2
                if abs(dx) >= reach or abs(dy) >= reach:
                    continue
                d = math.hypot(dx, dy) or 0.01
                if d < reach:
                    k = force * (reach - d) / d
                    moves[i][0] += dx * k
                    moves[i][1] += dy * k
                    moves[j][0] -= dx * k
                    moves[j][1] -= dy * k
        for p, move, edge in zip(points, moves, inset):
            for axis, limit in ((0, W), (1, height)):
                p[axis] = min(max(p[axis] + move[axis], edge), limit - edge)


def settle(points, sizes, inset, height, steps=160):
    """Fix the few that still touch. False if they do not fit."""
    for _ in range(steps):
        worst = 0.0
        for i, p in enumerate(points):
            for j in range(i):
                q = points[j]
                dx, dy = p[0] - q[0], p[1] - q[1]
                need = (sizes[i] + sizes[j]) / 2 + GAP
                if abs(dx) >= need or abs(dy) >= need:
                    continue
                d = apart(dx, dy) or 0.01
                if d < need:
                    worst = max(worst, need - d)
                    k = (need - d) / d / 2
                    p[0], p[1], q[0], q[1] = p[0] + dx * k, p[1] + dy * k, q[0] - dx * k, q[1] - dy * k
        for p, edge in zip(points, inset):
            for axis, limit in ((0, W), (1, height)):
                p[axis] = min(max(p[axis], edge), limit - edge)
        if worst < 1.5:
            return True
    return False
