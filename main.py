"""Pygame GUI for weighted-terrain, 8-dir, multi-checkpoint pathfinding visualization."""

import sys
import time

import pygame

from maze import TERRAIN_FREE, TERRAIN_MUD, TERRAIN_ROUGH, Maze
from solver import Solver

pygame.init()
pygame.font.init()

CELL_SIZE, ROWS, COLS, PANEL_WIDTH = 24, 25, 35, 380
WIDTH, HEIGHT = COLS * CELL_SIZE + PANEL_WIDTH, ROWS * CELL_SIZE
COLOR_FREE, COLOR_WALL_BG, COLOR_PANEL, COLOR_TEXT = (245, 245, 245), (50, 50, 50), (45, 45, 45), (230, 230, 230)
COLOR_ROUGH, COLOR_MUD, COLOR_CHECKPOINT = (195, 230, 175), (190, 155, 115), (230, 145, 30)
COLOR_PATH_BG, COLOR_VISITED_BG, COLOR_PATH_BATCH_BG = (255, 245, 220), (220, 235, 255), (115, 225, 200)
BATCH_PATH_COLORS = (COLOR_PATH_BATCH_BG, (255, 200, 90), (225, 185, 255), (150, 235, 145))
MAIN_FONT = pygame.font.SysFont("consolas", 16)
SMALL_FONT = pygame.font.SysFont("consolas", 11, bold=True)
TITLE_FONT = pygame.font.SysFont("consolas", 20, bold=True)
EMOJI_START, EMOJI_GOAL, EMOJI_PATH, EMOJI_VISITED, EMOJI_CHECKPOINT = "🤖", "🎯", "⭐", "🔵", "🚩"
WALL_ICONS = ["🧱", "🌳", "🏠", "🚧", "🏢"]
ALGOS = ("bfs", "dfs", "greedy")
ALGO_DISPLAY = {"bfs": "BFS", "dfs": "DFS", "greedy": "GREEDY (GBFS)"}
ALGO_SHORT = {"bfs": "BFS", "dfs": "DFS", "greedy": "GBFS"}
BRUSH_MODES = (("wall", "Tường"), ("rough", "Cỏ (x3)"), ("mud", "Bùn (x6)"), ("free", "Đường (x1)"))
BRUSH_TERRAIN = {"rough": TERRAIN_ROUGH, "mud": TERRAIN_MUD, "free": TERRAIN_FREE}
MAP_MODES = ("prim", "weighted", "empty")
HELP_LINES = (
    "Chuột trái: vẽ theo cọ | T: đổi cọ",
    "S / G: đặt Start / Goal",
    "P: thêm/bỏ Điểm qua | X: xóa Điểm qua",
    "1-3: BFS / DFS / Greedy (GBFS)",
    "8: 4 hướng <-> 8 hướng (chéo)",
    "M: đổi bản đồ (Prim / Địa hình / Trống)",
    "B: Generator / Batch | C: đổi màu Batch",
    "W: ẩn/hiện vật thể | R: tạo mới | Space: chạy",
)


def load_emoji_font(size: int):
    """Tải font emoji hệ thống với fallback Arial."""
    for name in ("Apple Color Emoji", "Segoe UI Emoji", "Noto Color Emoji", "Symbola"):
        try:
            f = pygame.font.SysFont(name, size)
            if f.render("🤖", True, (255, 255, 255)).get_width() > 0:
                return f
        except (pygame.error, OSError):
            continue
    return pygame.font.SysFont("arial", size)


EMOJI_FONT = load_emoji_font(int(CELL_SIZE * 0.9))


class GUI:
    """Interactive Pygame visualizer for Maze + Solver."""

    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("AI (CSE3050) - Tìm kiếm đường đi đa địa hình 🧩➡️🚩➡️🎯")
        self.canvas, self.maze = pygame.Surface((WIDTH, HEIGHT)), Maze(ROWS, COLS)
        self.start = self.goal = self.path_reveal_start = None
        self.solver_generator = self.solver_start_time = self.solver_live_time_ms = None
        self.visited, self.path, self.reveal_path, self.reveal_path_set = set(), [], [], set()
        self.current_algo, self.last_stats, self.status_message, self.last_cost = "bfs", {}, "", 0.0
        self.show_wall_icons = self.use_generator_mode = self._maze_dirty = self._run_is_generator = True
        self.allow_diagonal = False
        self.brush_idx = self._map_mode_idx = self._batch_color_idx = 0
        self.batch_path_color = COLOR_PATH_BATCH_BG
        self._mode_setter = self._static_maze_surf = self._panel_surf = self._panel_key = self._last_grid_key = None
        self._emoji_cache, self._badge_cache, self._cp_num_cache = {}, {}, {}
        self._help_surfs = [MAIN_FONT.render(line, True, COLOR_TEXT) for line in HELP_LINES]
        self._title_surf = TITLE_FONT.render("Bảng thông tin", True, COLOR_TEXT)
        self._dim_overlay = pygame.Surface((COLS * CELL_SIZE, ROWS * CELL_SIZE), pygame.SRCALPHA)
        self._dim_overlay.fill((0, 0, 0, 110))
        for ic in (EMOJI_START, EMOJI_GOAL, EMOJI_PATH, EMOJI_VISITED, EMOJI_CHECKPOINT, *WALL_ICONS):
            try:
                self._emoji_cache[ic] = EMOJI_FONT.render(ic, True, (255, 255, 255))
            except (pygame.error, OSError):
                self._emoji_cache[ic] = MAIN_FONT.render("?", True, (255, 255, 255))
        self._badge_cache = {
            TERRAIN_ROUGH: SMALL_FONT.render("x3", True, (45, 95, 35)),
            TERRAIN_MUD: SMALL_FONT.render("x6", True, (85, 45, 20)),
        }

    @property
    def brush_mode(self) -> str:
        return BRUSH_MODES[self.brush_idx][0]

    def _blit_emoji(self, target, icon: str, rect: tuple[int, int, int, int]):
        s = self._emoji_cache[icon]
        target.blit(s, (rect[0] + (rect[2] - s.get_width()) // 2, rect[1] + (rect[3] - s.get_height()) // 2 - 1))

    def _draw_cell(self, pos: tuple[int, int], color, icon: str | None = None):
        r, c = pos
        rect = (c * CELL_SIZE, r * CELL_SIZE, CELL_SIZE - 1, CELL_SIZE - 1)
        pygame.draw.rect(self.canvas, color, rect)
        if icon:
            self._blit_emoji(self.canvas, icon, rect)
        return rect

    def _rebuild_static_maze(self):
        surf, cs = pygame.Surface((COLS * CELL_SIZE, ROWS * CELL_SIZE)), CELL_SIZE - 1
        colors = {0: COLOR_FREE, 1: COLOR_WALL_BG, TERRAIN_ROUGH: COLOR_ROUGH, TERRAIN_MUD: COLOR_MUD}
        for r, row in enumerate(self.maze.grid):
            for c, val in enumerate(row):
                rect = (c * CELL_SIZE, r * CELL_SIZE, cs, cs)
                pygame.draw.rect(surf, colors.get(val, COLOR_FREE), rect)
                if val == 1 and self.show_wall_icons:
                    self._blit_emoji(surf, WALL_ICONS[(r + c) % len(WALL_ICONS)], rect)
                elif val in self._badge_cache:
                    b = self._badge_cache[val]
                    surf.blit(b, (rect[0] + (rect[2] - b.get_width()) // 2, rect[1] + (rect[3] - b.get_height()) // 2))
        self._static_maze_surf, self._maze_dirty = surf, False

    def update_path_reveal(self):
        if not self.path or self.path_reveal_start is None:
            return
        expected = min(int((time.time() - self.path_reveal_start) * 35), len(self.path))
        if expected > len(self.reveal_path):
            seg = self.path[len(self.reveal_path):expected]
            self.reveal_path.extend(seg)
            self.reveal_path_set.update(seg)

    def draw_grid(self):
        key = (
            self._maze_dirty, self.start, self.goal, tuple(self.maze.checkpoints),
            len(self.visited), len(self.reveal_path), self._run_is_generator,
            self.batch_path_color, self.solver_generator is not None,
        )
        if key == self._last_grid_key:
            return
        if self._maze_dirty or self._static_maze_surf is None:
            self._rebuild_static_maze()
        self.canvas.blit(self._static_maze_surf, (0, 0))
        if self.solver_generator is not None:
            self.canvas.blit(self._dim_overlay, (0, 0))
        endpoints = {p for p in (self.start, self.goal, *self.maze.checkpoints) if p is not None}
        path_col = COLOR_PATH_BG if self._run_is_generator else self.batch_path_color
        for cells, col, icon, skip in (
            (self.visited, COLOR_VISITED_BG, EMOJI_VISITED, endpoints | self.reveal_path_set),
            (self.reveal_path, path_col, EMOJI_PATH, endpoints),
        ):
            for pos in cells:
                if pos not in skip:
                    self._draw_cell(pos, col, icon)
        for idx, cp in enumerate(self.maze.checkpoints, start=1):
            rect = self._draw_cell(cp, COLOR_CHECKPOINT, EMOJI_CHECKPOINT)
            badge = self._cp_num_cache.get(idx) or self._cp_num_cache.setdefault(idx, SMALL_FONT.render(str(idx), True, (255, 255, 255)))
            self.canvas.blit(badge, (rect[0] + 2, rect[1] + 1))
        for pos, base, icon in ((self.start, (20, 120, 20), EMOJI_START), (self.goal, (160, 20, 20), EMOJI_GOAL)):
            if pos is not None:
                self._draw_cell(pos, base, icon)
        self._last_grid_key = key

    def draw_panel(self):
        live_ms = int((time.time() - self.solver_start_time) * 1000) if self.solver_generator else self.solver_live_time_ms
        key = (
            self.current_algo, self.allow_diagonal, self.brush_idx, self._map_mode_idx,
            self.use_generator_mode, self.batch_path_color, len(self.maze.checkpoints),
            len(self.visited), len(self.reveal_path), self.last_cost, live_ms,
            self.status_message, tuple((a, tuple(self.last_stats[a].values())) for a in ALGOS if a in self.last_stats),
        )
        if key == self._panel_key and self._panel_surf is not None:
            return
        surf = pygame.Surface((PANEL_WIDTH, HEIGHT))
        surf.fill(COLOR_PANEL)
        surf.blit(self._title_surf, (14, 8))
        y = 36
        for i, a in enumerate(ALGOS, start=1):
            surf.blit(MAIN_FONT.render(f"{i}: {ALGO_DISPLAY[a]}", True, (180, 255, 180) if a == self.current_algo else COLOR_TEXT), (14, y))
            y += 20
        y += 4
        t_lbl = f"Thực: {live_ms} ms" if self.solver_generator else f"Cuối: {live_ms if live_ms is not None else '-'} ms"
        lines = [
            f"Di chuyển: {'8 hướng' if self.allow_diagonal else '4 hướng'} | Cọ: {BRUSH_MODES[self.brush_idx][1]}",
            f"Chế độ: {'Generator' if self.use_generator_mode else 'Batch'} | Bản đồ: {MAP_MODES[self._map_mode_idx].upper()} | CP: {len(self.maze.checkpoints)}",
            f"Duyệt: {len(self.visited)} | Dài: {len(self.reveal_path)} | Chi phí: {self.last_cost}",
            f"Thời gian: {t_lbl}", "Kết quả cuối:",
            *[
                f"{ALGO_SHORT[a]}: {self.last_stats[a]['time_ms']}ms | c={self.last_stats[a].get('cost', 0)} | v={self.last_stats[a]['visited_count']} | p={self.last_stats[a]['path_len']}"
                if a in self.last_stats else f"{ALGO_SHORT[a]}: -" for a in ALGOS
            ],
            f"Trạng thái: {self.status_message}", "Hướng dẫn:",
        ]
        for idx, txt in enumerate(lines):
            surf.blit(MAIN_FONT.render(txt, True, (255, 230, 150) if idx == 4 else COLOR_TEXT), (14, y))
            y += 22 if idx in (1, 3, 8, 9) else 19
        for h_surf in self._help_surfs:
            surf.blit(h_surf, (14, y))
            y += 18
        self._panel_surf, self._panel_key = surf, key
        self.canvas.blit(surf, (COLS * CELL_SIZE, 0))

    def _clear_run_state(self):
        self.visited.clear()
        self.path, self.reveal_path, self.last_cost = [], [], 0.0
        self.reveal_path_set.clear()
        self.path_reveal_start = self.solver_generator = self.solver_start_time = self._last_grid_key = None

    def start_solver(self):
        if self.start is None or self.goal is None:
            self.status_message = "Hãy đặt Start và Goal trước!"
            return
        self._clear_run_state()
        self._run_is_generator = self.use_generator_mode
        solver, checkpoints, self.solver_start_time = Solver(self.maze.grid), list(self.maze.checkpoints), time.time()
        if self.use_generator_mode:
            self.solver_generator = solver.solve(self.start, self.goal, mode=self.current_algo, as_generator=True, allow_diagonal=self.allow_diagonal, checkpoints=checkpoints)
            self.status_message = f"Đang chạy: {self.current_algo.upper()}..."
            return
        t0 = time.perf_counter()
        visited, _, self.path = solver.solve(self.start, self.goal, mode=self.current_algo, as_generator=False, allow_diagonal=self.allow_diagonal, checkpoints=checkpoints)
        elapsed = round((time.perf_counter() - t0) * 1000, 3)
        self.visited, self.last_cost = set(visited), round(solver.path_cost(self.path), 2)
        self.path_reveal_start, self.solver_live_time_ms = time.time(), elapsed
        self.last_stats[self.current_algo] = {"time_ms": elapsed, "visited_count": len(self.visited), "path_len": len(self.path), "cost": self.last_cost}
        self.status_message = f"Xong! Chi phí = {self.last_cost}" if self.path else "Không tìm được đường đi"

    def update_solver(self):
        if self.solver_generator is None:
            return
        try:
            self.visited.add(next(self.solver_generator))
        except StopIteration as error:
            res = error.value if isinstance(error.value, dict) else {}
            self.path, elapsed = res.get("path", []), res.get("time_ms", 0)
            self.last_cost = res.get("total_cost", round(Solver(self.maze.grid).path_cost(self.path), 2))
            self.solver_live_time_ms, self.reveal_path = elapsed, []
            self.reveal_path_set.clear()
            self.path_reveal_start, self.solver_generator, self.solver_start_time = time.time(), None, None
            self.last_stats[self.current_algo] = {"time_ms": elapsed, "visited_count": res.get("visited_count", len(self.visited)), "path_len": len(self.path), "cost": self.last_cost}
            self.status_message = f"Xong! Chi phí = {self.last_cost}" if self.path else "Không tìm được đường đi"

    def handle_mouse_logical(self, lx: int, ly: int, button: int):
        if self.solver_generator is not None or button != 1 or lx >= COLS * CELL_SIZE:
            return
        row, col = ly // CELL_SIZE, lx // CELL_SIZE
        if not self.maze.is_in_bounds(row, col):
            return
        try:
            self.maze.toggle_wall(row, col) if self.brush_mode == "wall" else self.maze.set_terrain(row, col, BRUSH_TERRAIN[self.brush_mode])
            self._clear_run_state()
            self._maze_dirty, self.status_message = True, ""
        except ValueError as error:
            self.status_message = str(error)

    def _apply_map_mode(self):
        (self.maze.generate_prim, self.maze.generate_weighted_terrain, self.maze.generate_empty)[self._map_mode_idx]()
        self.start = self.goal = self.solver_live_time_ms = None
        self._clear_run_state()
        self._maze_dirty = True

    def reset_all(self):
        self._apply_map_mode()
        self.status_message = f"Bản đồ mới: {MAP_MODES[self._map_mode_idx].upper()}"

    def _nearest_valid(self, r: int, c: int):
        r, c = max(0, min(self.maze.rows - 1, r)), max(0, min(self.maze.cols - 1, c))
        if self.maze.is_valid_cell(r, c):
            return (r, c)
        return next(((rr, cc) for rr in range(self.maze.rows) for cc in range(self.maze.cols) if self.maze.is_valid_cell(rr, cc)), None)

    def load_weighted_demo(self):
        """Khởi tạo sẵn kịch bản demo đa địa hình + checkpoint."""
        self._map_mode_idx = 1
        self._apply_map_mode()
        mid_r = self.maze.rows // 2
        st, gl = self._nearest_valid(mid_r, 2), self._nearest_valid(mid_r, self.maze.cols - 3)
        if st:
            self.maze.set_start(st)
            self.start = self.maze.start
        if gl and gl != st:
            self.maze.set_goal(gl)
            self.goal = self.maze.goal
        cp = self._nearest_valid(max(1, mid_r - 6), max(0, self.maze.cols // 2 - 1))
        if cp and cp not in (self.start, self.goal):
            self.maze.toggle_checkpoint(cp)
        self.status_message = "Demo địa hình! Space chạy, 1-3 đổi thuật toán, 8 đi chéo"

    def _cycle_brush(self):
        self.brush_idx = (self.brush_idx + 1) % len(BRUSH_MODES)
        self.status_message = f"Cọ vẽ: {BRUSH_MODES[self.brush_idx][1]}"

    def _cycle_batch_color(self):
        self._batch_color_idx = (self._batch_color_idx + 1) % len(BATCH_PATH_COLORS)
        self.batch_path_color = BATCH_PATH_COLORS[self._batch_color_idx]
        self._last_grid_key, self.status_message = None, f"Màu đường Batch #{self._batch_color_idx + 1}"

    def _toggle_wall_icons(self):
        self.show_wall_icons, self._maze_dirty, self._last_grid_key = not self.show_wall_icons, True, None
        self.status_message = "HIỆN vật thể" if self.show_wall_icons else "ẨN vật thể"

    def _process_events(self):
        algo_keys = {pygame.K_1: "bfs", pygame.K_2: "dfs", pygame.K_3: "greedy"}
        pos_keys = {pygame.K_s: "start", pygame.K_g: "goal", pygame.K_p: "checkpoint"}
        instant_keys = {pygame.K_t: self._cycle_brush, pygame.K_c: self._cycle_batch_color, pygame.K_r: self.reset_all, pygame.K_w: self._toggle_wall_icons, pygame.K_SPACE: self.start_solver}

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                lx, ly = event.pos
                if self._mode_setter and self.solver_generator is None:
                    try:
                        {"start": self.maze.set_start, "goal": self.maze.set_goal, "checkpoint": self.maze.toggle_checkpoint}[self._mode_setter]((ly // CELL_SIZE, lx // CELL_SIZE))
                        self.start, self.goal, self.status_message = self.maze.start, self.maze.goal, ""
                        self._clear_run_state()
                    except ValueError as error:
                        self.status_message = str(error)
                    self._mode_setter = None
                else:
                    self._mode_setter = None
                    self.handle_mouse_logical(lx, ly, event.button)
            elif event.type == pygame.KEYDOWN:
                key = event.key
                if key in instant_keys:
                    instant_keys[key]()
                elif self.solver_generator:
                    self.status_message = "Đợi chạy xong đã!"
                elif key in pos_keys:
                    self._mode_setter = pos_keys[key]
                    self.status_message = f"Click ô để đặt {self._mode_setter}..."
                elif key == pygame.K_x:
                    self.maze.clear_checkpoints()
                    self._clear_run_state()
                    self.status_message = "Đã xóa toàn bộ Checkpoint"
                elif key == pygame.K_8:
                    self.allow_diagonal = not self.allow_diagonal
                    self.status_message = f"Di chuyển: {'8 hướng (chéo)' if self.allow_diagonal else '4 hướng'}"
                elif key == pygame.K_m:
                    self._map_mode_idx = (self._map_mode_idx + 1) % len(MAP_MODES)
                    self._apply_map_mode()
                    self.status_message = f"Bản đồ: {MAP_MODES[self._map_mode_idx].upper()}"
                elif key == pygame.K_b:
                    self.use_generator_mode = not self.use_generator_mode
                    self.status_message = f"Chế độ: {'GENERATOR' if self.use_generator_mode else 'BATCH'}"
                elif key in algo_keys:
                    self.current_algo = algo_keys[key]
                    self.status_message = f"Thuật toán: {self.current_algo.upper()}"

    def run(self):
        clock = pygame.time.Clock()
        while True:
            clock.tick(60)
            self._process_events()
            if self.solver_generator is not None:
                self.update_solver()
            self.update_path_reveal()
            self.draw_grid()
            self.draw_panel()
            self.screen.blit(self.canvas, (0, 0))
            pygame.display.flip()


if __name__ == "__main__":
    gui = GUI()
    gui.load_weighted_demo()
    gui.run()
