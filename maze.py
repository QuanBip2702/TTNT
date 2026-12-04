"""Maze grid representation and procedural generators."""

import random


class Maze:
    """2D binary maze grid (0 = free cell, 1 = wall)."""

    def __init__(self, rows: int = 25, cols: int = 35):
        if rows < 1 or cols < 1:
            raise ValueError("rows and cols must be >= 1")
        self.rows, self.cols, self.grid = rows, cols, []
        self.start = self.goal = None
        self.generate_prim()

    def is_in_bounds(self, r: int, c: int) -> bool:
        return 0 <= r < self.rows and 0 <= c < self.cols

    def is_valid_cell(self, r: int, c: int) -> bool:
        return self.is_in_bounds(r, c) and self.grid[r][c] == 0

    def get_start(self):
        return self.start

    def get_goal(self):
        return self.goal

    def _set_endpoint(self, pos, other, label: str):
        r, c = pos
        if not self.is_valid_cell(r, c):
            raise ValueError(f"{label} không hợp lệ (out of bounds hoặc là tường).")
        if other == pos:
            raise ValueError(f"{label} không được trùng với điểm còn lại.")
        self.grid[r][c] = 0
        return pos

    def set_start(self, pos):
        self.start = self._set_endpoint(pos, self.goal, "Start")

    def set_goal(self, pos):
        self.goal = self._set_endpoint(pos, self.start, "Goal")

    def toggle_wall(self, r: int, c: int):
        if not self.is_in_bounds(r, c):
            raise ValueError("Tọa độ nằm ngoài biên mê cung.")
        if (r, c) in (self.start, self.goal):
            raise ValueError("Không thể đặt tường lên Start hoặc Goal.")
        self.grid[r][c] ^= 1

    def generate_empty(self):
        self.grid = [[0] * self.cols for _ in range(self.rows)]
        self.start = self.goal = None

    def generate_random(self, density: float = 0.28):
        self.grid = [[1 if random.random() < density else 0 for _ in range(self.cols)] for _ in range(self.rows)]
        self.start = self.goal = None

    def generate_prim(self):
        """Sinh mê cung cây khung liên thông bằng thuật toán Prim ngẫu nhiên (1D padded)."""
        rows, cols, w = self.rows, self.cols, self.cols + 2
        flat = bytearray([2] * w + ([2] + [1] * cols + [2]) * rows + [2] * w)
        in_walls = bytearray(len(flat))
        start = random.randrange(1, rows + 1) * w + random.randrange(1, cols + 1)
        flat[start] = 0
        walls = [nb for nb in (start - w, start + w, start - 1, start + 1) if flat[nb] == 1]
        for nb in walls:
            in_walls[nb] = 1
        while walls:
            idx = random.randrange(len(walls))
            walls[idx], walls[-1] = walls[-1], walls[idx]
            u = walls.pop()
            if flat[u] == 1 and ((flat[u - w] == 0) + (flat[u + w] == 0) + (flat[u - 1] == 0) + (flat[u + 1] == 0) == 1):
                flat[u] = 0
                for nb in (u - w, u + w, u - 1, u + 1):
                    if flat[nb] == 1 and not in_walls[nb]:
                        in_walls[nb] = 1
                        walls.append(nb)
        self.grid = [[flat[r * w + 1 + c] for c in range(cols)] for r in range(1, rows + 1)]
        self.start = self.goal = None

    def get_walls(self):
        return self.grid
