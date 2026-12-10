"""Maze grid representation, weighted terrains, checkpoints, and generators."""

import random

TERRAIN_FREE, TERRAIN_WALL, TERRAIN_ROUGH, TERRAIN_MUD = 0, 1, 2, 3
TERRAIN_COST = {TERRAIN_FREE: 1, TERRAIN_ROUGH: 3, TERRAIN_MUD: 6}


class Maze:
    """2D weighted maze grid (0=free, 1=wall, 2=rough x3, 3=mud x6)."""

    def __init__(self, rows: int = 25, cols: int = 35):
        if rows < 1 or cols < 1:
            raise ValueError("rows and cols must be >= 1")
        self.rows, self.cols, self.grid = rows, cols, []
        self.start = self.goal = None
        self.checkpoints: list[tuple[int, int]] = []
        self.generate_prim()

    def is_in_bounds(self, r: int, c: int) -> bool:
        return 0 <= r < self.rows and 0 <= c < self.cols

    def is_valid_cell(self, r: int, c: int) -> bool:
        return self.is_in_bounds(r, c) and self.grid[r][c] != TERRAIN_WALL

    def get_start(self):
        return self.start

    def get_goal(self):
        return self.goal

    def _set_endpoint(self, pos, other, label: str):
        if not self.is_valid_cell(*pos):
            raise ValueError(f"{label} không hợp lệ (out of bounds hoặc là tường).")
        if other == pos:
            raise ValueError(f"{label} không được trùng với điểm còn lại.")
        if pos in self.checkpoints:
            self.checkpoints.remove(pos)
        return pos

    def set_start(self, pos):
        self.start = self._set_endpoint(pos, self.goal, "Start")

    def set_goal(self, pos):
        self.goal = self._set_endpoint(pos, self.start, "Goal")

    def _check_editable(self, r: int, c: int, block_wall: bool):
        if not self.is_in_bounds(r, c):
            raise ValueError("Tọa độ nằm ngoài biên mê cung.")
        if block_wall and (r, c) in (self.start, self.goal, *self.checkpoints):
            raise ValueError("Không thể đặt tường lên Start, Goal hoặc Checkpoint.")

    def toggle_wall(self, r: int, c: int):
        self._check_editable(r, c, True)
        self.grid[r][c] = TERRAIN_FREE if self.grid[r][c] == TERRAIN_WALL else TERRAIN_WALL

    def set_terrain(self, r: int, c: int, terrain: int):
        if terrain not in (TERRAIN_FREE, TERRAIN_WALL, TERRAIN_ROUGH, TERRAIN_MUD):
            raise ValueError(f"Loại địa hình không hợp lệ: {terrain}")
        self._check_editable(r, c, terrain == TERRAIN_WALL)
        self.grid[r][c] = terrain

    def toggle_checkpoint(self, pos: tuple[int, int]):
        if not self.is_valid_cell(*pos):
            raise ValueError("Checkpoint không hợp lệ (out of bounds hoặc là tường).")
        if pos in (self.start, self.goal):
            raise ValueError("Checkpoint không được trùng với Start hoặc Goal.")
        self.checkpoints.remove(pos) if pos in self.checkpoints else self.checkpoints.append(pos)

    def clear_checkpoints(self):
        self.checkpoints.clear()

    def _reset(self, grid: list[list[int]]):
        self.grid, self.start, self.goal, self.checkpoints = grid, None, None, []

    def generate_empty(self):
        self._reset([[TERRAIN_FREE] * self.cols for _ in range(self.rows)])

    def generate_random(self, density: float = 0.28):
        self._reset([[TERRAIN_WALL if random.random() < density else TERRAIN_FREE for _ in range(self.cols)] for _ in range(self.rows)])

    def generate_weighted_terrain(self):
        """Sinh bản đồ đa địa hình (đường, cỏ x3, bùn x6, tường) để so sánh thuật toán."""
        rows, cols, mid_r = self.rows, self.cols, self.rows // 2
        grid = [[TERRAIN_FREE] * cols for _ in range(rows)]
        for val, dr, c1, c2 in ((TERRAIN_ROUGH, 6, cols // 4, (3 * cols) // 4), (TERRAIN_MUD, 3, cols // 3, (2 * cols) // 3)):
            if c1 < c2 and cols >= 6:
                for r in range(max(1, mid_r - dr), min(rows - 1, mid_r + dr + 1)):
                    grid[r][max(2, c1):min(cols - 2, c2)] = [val] * max(0, min(cols - 2, c2) - max(2, c1))
        for r in range(2, rows - 2):
            if abs(r - mid_r) in (5, 8) and cols >= 10:
                grid[r][cols // 4 - 1] = grid[r][(3 * cols) // 4] = TERRAIN_WALL
        if rows >= 8 and cols >= 12:
            for r in range(3, mid_r - 4):
                grid[r][cols // 2] = TERRAIN_WALL
            for r in range(mid_r + 5, rows - 3):
                grid[r][cols // 2 - 1] = TERRAIN_WALL
        self._reset(grid)

    def generate_prim(self):
        """Sinh mê cung cây khung liên thông bằng thuật toán Prim ngẫu nhiên (1D padded)."""
        rows, cols, w = self.rows, self.cols, self.cols + 2
        flat = bytearray([2] * w + ([2] + [1] * cols + [2]) * rows + [2] * w)
        in_w = bytearray(len(flat))
        s = random.randrange(1, rows + 1) * w + random.randrange(1, cols + 1)
        flat[s] = 0
        walls = [nb for nb in (s - w, s + w, s - 1, s + 1) if flat[nb] == 1]
        for nb in walls:
            in_w[nb] = 1
        while walls:
            i = random.randrange(len(walls))
            walls[i], walls[-1] = walls[-1], walls[i]
            u = walls.pop()
            if flat[u] == 1 and ((flat[u - w] == 0) + (flat[u + w] == 0) + (flat[u - 1] == 0) + (flat[u + 1] == 0) == 1):
                flat[u] = 0
                for nb in (u - w, u + w, u - 1, u + 1):
                    if flat[nb] == 1 and not in_w[nb]:
                        in_w[nb] = 1
                        walls.append(nb)
        self._reset([[flat[r * w + 1 + c] for c in range(cols)] for r in range(1, rows + 1)])

    def get_walls(self):
        return self.grid
