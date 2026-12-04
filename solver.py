"""Grid pathfinding solvers (BFS, DFS, Dijkstra, A*) using 1D sentinel-padded arrays."""

import time
from collections import deque
from heapq import heappop, heappush

Cell = tuple[int, int]
_INF = 10**9


class Solver:
    """Pathfinding solver supporting generator (animation) and batch modes."""

    def __init__(self, grid: list[list[int]]):
        self.grid = grid
        self.rows = len(grid)
        self.cols = len(grid[0]) if self.rows else 0

    def in_bounds(self, r: int, c: int) -> bool:
        return 0 <= r < self.rows and 0 <= c < self.cols

    def is_free(self, r: int, c: int) -> bool:
        return self.in_bounds(r, c) and self.grid[r][c] == 0

    def neighbors(self, cell: Cell):
        r, c = cell
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            if self.is_free(r + dr, c + dc):
                yield (r + dr, c + dc)

    @staticmethod
    def manhattan(a: Cell, b: Cell) -> int:
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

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

    def _run_core(self, start: Cell | None, goal: Cell | None, mode: str):
        if start is None or goal is None or not self.is_free(*start) or not self.is_free(*goal):
            return [], {}, []
        w = self.cols + 2
        flat = bytearray([1] * w)
        for row in self.grid:
            flat.append(1)
            flat.extend(row)
            flat.append(1)
        flat.extend([1] * w)
        size, s_idx, g_idx = len(flat), (start[0] + 1) * w + start[1] + 1, (goal[0] + 1) * w + goal[1] + 1
        closed, parent_idx, visited_idx, found = bytearray(size), [-1] * size, [], False

        if mode == "bfs":
            closed[s_idx] = 1
            touched, q = [s_idx], deque([s_idx])
            while q:
                cur = q.popleft()
                visited_idx.append(cur)
                if cur == g_idx:
                    found = True
                    break
                for nb in (cur - w, cur + w, cur - 1, cur + 1):
                    if flat[nb] == 0 and not closed[nb]:
                        closed[nb], parent_idx[nb] = 1, cur
                        touched.append(nb)
                        q.append(nb)
        elif mode == "dfs":
            touched, stack = [], [(s_idx, -1)]
            while stack:
                cur, prev = stack.pop()
                if closed[cur]:
                    continue
                closed[cur], parent_idx[cur] = 1, prev
                touched.append(cur)
                visited_idx.append(cur)
                if cur == g_idx:
                    found = True
                    break
                for nb in (cur + 1, cur - 1, cur + w, cur - w):
                    if flat[nb] == 0 and not closed[nb]:
                        stack.append((nb, cur))
        else:
            use_h, gr, gc = mode in ("astar", "a*"), goal[0], goal[1]
            gscore = [_INF] * size
            gscore[s_idx] = 0
            h0 = abs(start[0] - gr) + abs(start[1] - gc) if use_h else 0
            touched, pq = [s_idx], [(h0, h0, s_idx)]
            while pq:
                _, _, cur = heappop(pq)
                if closed[cur]:
                    continue
                closed[cur] = 1
                visited_idx.append(cur)
                if cur == g_idx:
                    found = True
                    break
                ng = gscore[cur] + 1
                for nb in (cur - w, cur + w, cur - 1, cur + 1):
                    if flat[nb] == 0 and not closed[nb] and ng < gscore[nb]:
                        if parent_idx[nb] == -1:
                            touched.append(nb)
                        gscore[nb], parent_idx[nb] = ng, cur
                        h = (abs(nb // w - 1 - gr) + abs(nb % w - 1 - gc)) if use_h else 0
                        heappush(pq, (ng + h, h, nb))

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

    def _as_gen(self, start: Cell, goal: Cell, mode: str):
        t0 = time.perf_counter()
        visited_order, parent, path = self._run_core(start, goal, mode)
        time_ms = round((time.perf_counter() - t0) * 1000, 3)
        yield from visited_order
        return {"visited_order": visited_order, "parent": parent, "path": path, "visited_count": len(visited_order), "time_ms": time_ms}

    def solve_bfs_generator(self, start: Cell, goal: Cell):
        return self._as_gen(start, goal, "bfs")

    def solve_dfs_generator(self, start: Cell, goal: Cell):
        return self._as_gen(start, goal, "dfs")

    def solve_dijkstra_generator(self, start: Cell, goal: Cell):
        return self._as_gen(start, goal, "dijkstra")

    def solve_astar_generator(self, start: Cell, goal: Cell):
        return self._as_gen(start, goal, "astar")

    def run_bfs(self, start: Cell, goal: Cell):
        return self._run_core(start, goal, "bfs")

    def run_dfs(self, start: Cell, goal: Cell):
        return self._run_core(start, goal, "dfs")

    def run_dijkstra(self, start: Cell, goal: Cell):
        return self._run_core(start, goal, "dijkstra")

    def run_astar(self, start: Cell, goal: Cell):
        return self._run_core(start, goal, "astar")

    def solve(self, start: Cell, goal: Cell, mode: str = "bfs", as_generator: bool = False):
        """Run pathfinding in generator or batch mode for bfs/dfs/dijkstra/astar."""
        m = mode.lower()
        if m not in ("bfs", "dfs", "dijkstra", "astar", "a*"):
            raise ValueError(f"Unknown solver mode: {mode}")
        return self._as_gen(start, goal, m) if as_generator else self._run_core(start, goal, m)
