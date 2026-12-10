"""Grid pathfinding solvers (BFS, DFS, Greedy Best-First Search) with 4/8-dir and checkpoints."""

import math
import time
from collections import deque
from heapq import heappop, heappush

Cell = tuple[int, int]
SQRT2 = math.sqrt(2.0)
TERRAIN_COST = {0: 1, 2: 3, 3: 6}


class Solver:
    """Unified pathfinding solver supporting BFS, DFS, and Greedy (GBFS)."""

    def __init__(self, grid: list[list[int]]):
        self.grid = grid
        self.rows = len(grid)
        self.cols = len(grid[0]) if self.rows else 0

    def in_bounds(self, r: int, c: int) -> bool:
        return 0 <= r < self.rows and 0 <= c < self.cols

    def is_free(self, r: int, c: int) -> bool:
        return self.in_bounds(r, c) and self.grid[r][c] != 1

    def cell_cost(self, r: int, c: int) -> int:
        return TERRAIN_COST.get(self.grid[r][c], 1)

    @staticmethod
    def manhattan(a: Cell, b: Cell) -> int:
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    @staticmethod
    def octile(a: Cell, b: Cell) -> float:
        dr, dc = abs(a[0] - b[0]), abs(a[1] - b[1])
        return max(dr, dc) + (SQRT2 - 1.0) * min(dr, dc)

    def path_cost(self, path: list[Cell]) -> float:
        if len(path) < 2:
            return 0.0
        return sum((SQRT2 if path[i][0] != path[i + 1][0] and path[i][1] != path[i + 1][1] else 1.0) * self.cell_cost(*path[i + 1]) for i in range(len(path) - 1))

    @staticmethod
    def get_path(parent: dict[Cell, Cell | None], goal: Cell) -> list[Cell]:
        if goal not in parent:
            return []
        path, cur = [], goal
        while cur is not None:
            path.append(cur)
            cur = parent.get(cur)
        path.reverse()
        return path

    def _run_core(self, start: Cell | None, goal: Cell | None, mode: str, allow_diagonal: bool = False):
        if start is None or goal is None or not self.is_free(*start) or not self.is_free(*goal):
            return [], {}, []
        w = self.cols + 2
        flat = bytearray([1] * w)
        for row in self.grid:
            flat.append(1)
            flat.extend(1 if v == 1 else 0 for v in row)
            flat.append(1)
        flat.extend([1] * w)

        size, s_idx, g_idx = len(flat), (start[0] + 1) * w + start[1] + 1, (goal[0] + 1) * w + goal[1] + 1
        seen, parent_idx, visited_idx, found = bytearray(size), [-1] * size, [], False
        cards = (-w, w, -1, 1)
        diags = ((-w - 1, -w, -1), (-w + 1, -w, 1), (w - 1, w, -1), (w + 1, w, 1)) if allow_diagonal else ()

        def _adj(cur: int):
            for off in cards:
                if not flat[cur + off] and not seen[cur + off]:
                    yield cur + off
            for d, a, b in diags:
                if not flat[cur + d] and not flat[cur + a] and not flat[cur + b] and not seen[cur + d]:
                    yield cur + d

        if mode == "dfs":
            touched, stack = [], [(s_idx, -1)]
            while stack:
                cur, prev = stack.pop()
                if seen[cur]:
                    continue
                seen[cur], parent_idx[cur] = 1, prev
                touched.append(cur)
                visited_idx.append(cur)
                if cur == g_idx:
                    found = True
                    break
                for nb in reversed(tuple(_adj(cur))):
                    stack.append((nb, cur))
        else:
            is_bfs, gr1, gc1 = mode == "bfs", goal[0] + 1, goal[1] + 1
            seen[s_idx] = 1
            h0 = 0.0 if is_bfs else (self.octile(start, goal) if allow_diagonal else float(self.manhattan(start, goal)))
            touched, frontier = [s_idx], deque([s_idx]) if is_bfs else [(h0, s_idx)]
            while frontier:
                cur = frontier.popleft() if is_bfs else heappop(frontier)[1]
                visited_idx.append(cur)
                if cur == g_idx:
                    found = True
                    break
                for nb in _adj(cur):
                    seen[nb], parent_idx[nb] = 1, cur
                    touched.append(nb)
                    if is_bfs:
                        frontier.append(nb)
                    else:
                        dr, dc = abs(nb // w - gr1), abs(nb % w - gc1)
                        heappush(frontier, ((max(dr, dc) + (SQRT2 - 1.0) * min(dr, dc)) if allow_diagonal else float(dr + dc), nb))

        visited_order = [(i // w - 1, i % w - 1) for i in visited_idx]
        parent = {(i // w - 1, i % w - 1): (None if parent_idx[i] == -1 else (parent_idx[i] // w - 1, parent_idx[i] % w - 1)) for i in touched}
        path = []
        if found:
            cur = g_idx
            while cur != -1:
                path.append((cur // w - 1, cur % w - 1))
                cur = parent_idx[cur]
            path.reverse()
        return visited_order, parent, path

    def _run_waypoints(self, start: Cell | None, goal: Cell | None, mode: str, allow_diagonal: bool = False, checkpoints: list[Cell] | None = None):
        if not checkpoints:
            return self._run_core(start, goal, mode, allow_diagonal)
        if start is None or goal is None:
            return [], {}, []
        stops, merged_v, seen_v, merged_p, merged_path = [start, *checkpoints, goal], [], set(), {}, []
        for idx in range(len(stops) - 1):
            leg_v, leg_p, leg_path = self._run_core(stops[idx], stops[idx + 1], mode, allow_diagonal)
            for cell in leg_v:
                if cell not in seen_v:
                    seen_v.add(cell)
                    merged_v.append(cell)
            for k, v in leg_p.items():
                merged_p.setdefault(k, v)
            if not leg_path:
                return merged_v, merged_p, []
            merged_path.extend(leg_path if idx == 0 else leg_path[1:])
        return merged_v, merged_p, merged_path

    def _as_gen(self, start: Cell, goal: Cell, mode: str, allow_diagonal: bool = False, checkpoints: list[Cell] | None = None):
        t0 = time.perf_counter()
        visited_order, parent, path = self._run_waypoints(start, goal, mode, allow_diagonal, checkpoints)
        ms = round((time.perf_counter() - t0) * 1000, 3)
        yield from visited_order
        return {"visited_order": visited_order, "parent": parent, "path": path, "visited_count": len(visited_order), "time_ms": ms, "total_cost": round(self.path_cost(path), 2)}

    def solve(self, start: Cell, goal: Cell, mode: str = "bfs", as_generator: bool = False, allow_diagonal: bool = False, checkpoints: list[Cell] | None = None):
        """Run pathfinding in generator or batch mode for bfs/dfs/greedy."""
        m = mode.lower()
        if m not in ("bfs", "dfs", "greedy", "gbfs"):
            raise ValueError(f"Unknown solver mode: {mode}")
        return self._as_gen(start, goal, m, allow_diagonal, checkpoints) if as_generator else self._run_waypoints(start, goal, m, allow_diagonal, checkpoints)
