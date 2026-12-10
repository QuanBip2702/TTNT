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
MAIN_FONT, SMALL_FONT, TITLE_FONT = pygame.font.SysFont("consolas", 16), pygame.font.SysFont("consolas", 11, bold=True), pygame.font.SysFont("consolas", 20, bold=True)
EMOJI_START, EMOJI_GOAL, EMOJI_PATH, EMOJI_VISITED, EMOJI_CHECKPOINT = "🤖", "🎯", "⭐", "🔵", "🚩"
WALL_ICONS, ALGOS = ["🧱", "🌳", "🏠", "🚧", "🏢"], ("bfs", "dfs", "greedy")
ALGO_DISPLAY, ALGO_SHORT = {"bfs": "BFS", "dfs": "DFS", "greedy": "GREEDY (GBFS)"}, {"bfs": "BFS", "dfs": "DFS", "greedy": "GBFS"}
BRUSH_MODES = (("wall", "Tường"), ("rough", "Cỏ (x3)"), ("mud", "Bùn (x6)"), ("free", "Đường (x1)"))
BRUSH_TERRAIN, MAP_MODES = {"rough": TERRAIN_ROUGH, "mud": TERRAIN_MUD, "free": TERRAIN_FREE}, ("prim", "weighted", "empty")
HELP_LINES = (
    "Chuột trái: vẽ theo cọ | T: đổi cọ", "S / G: đặt Start / Goal", "P: thêm/bỏ Điểm qua | X: xóa Điểm qua",
    "1-3: BFS / DFS / Greedy (GBFS)", "8: 4 hướng <-> 8 hướng (chéo)", "M: đổi bản đồ (Prim / Địa hình / Trống)",
    "B: Generator / Batch | C: đổi màu Batch", "W: ẩn/hiện vật thể | R: tạo mới | Space: chạy",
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
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
        pygame.display.set_caption("AI (CSE3050) - Tìm kiếm đường đi đa địa hình 🧩➡️🚩➡️🎯")
        self.canvas, self.maze = pygame.Surface((WIDTH, HEIGHT)), Maze(ROWS, COLS)
        self.start = self.goal = self.path_reveal_start = self.solver_generator = self.solver_start_time = self.solver_live_time_ms = None
        self.visited, self.path, self.reveal_path, self.reveal_path_set = set(), [], [], set()
        self.current_algo, self.last_stats, self.status_message, self.last_cost = "bfs", {}, "", 0.0
        self.show_wall_icons, self.use_generator_mode, self.allow_diagonal, self._maze_dirty, self._run_is_generator = True, True, False, True, True
        self.brush_idx = self._map_mode_idx = self._batch_color_idx = 0
        self.batch_path_color = COLOR_PATH_BATCH_BG
        self._mode_setter = self._static_maze_surf = self._dim_overlay = self._panel_surf = self._panel_key = self._last_grid_key = None
        self._emoji_cache, self._badge_cache, self._cp_num_cache = {}, {}, {}
        self._help_surfs = [MAIN_FONT.render(line, True, COLOR_TEXT) for line in HELP_LINES]
        self._title_surf = TITLE_FONT.render("Bảng thông tin", True, COLOR_TEXT)
        self._rebuild_caches()

    @property
    def brush_mode(self) -> str:
        return BRUSH_MODES[self.brush_idx][0]

    def _rebuild_caches(self):
        self._emoji_cache = {}
        for ic in (EMOJI_START, EMOJI_GOAL, EMOJI_PATH, EMOJI_VISITED, EMOJI_CHECKPOINT, *WALL_ICONS):
            try:
                self._emoji_cache[ic] = EMOJI_FONT.render(ic, True, (255, 255, 255))
            except (pygame.error, OSError):
                self._emoji_cache[ic] = MAIN_FONT.render("?", True, (255, 255, 255))
        self._badge_cache = {TERRAIN_ROUGH: SMALL_FONT.render("x3", True, (45, 95, 35)), TERRAIN_MUD: SMALL_FONT.render("x6", True, (85, 45, 20))}
        self._dim_overlay = pygame.Surface((COLS * CELL_SIZE, ROWS * CELL_SIZE), pygame.SRCALPHA)
        self._dim_overlay.fill((0, 0, 0, 110))
        self._panel_key, self._last_grid_key, self._maze_dirty = None, None, True

    def _rebuild_static_maze(self):
        surf, cs = pygame.Surface((COLS * CELL_SIZE, ROWS * CELL_SIZE)), CELL_SIZE - 1
        colors = {0: COLOR_FREE, 1: COLOR_WALL_BG, TERRAIN_ROUGH: COLOR_ROUGH, TERRAIN_MUD: COLOR_MUD}
        for r, row in enumerate(self.maze.grid):
            for c, val in enumerate(row):
                rect = (c * CELL_SIZE, r * CELL_SIZE, cs, cs)
                pygame.draw.rect(surf, colors.get(val, COLOR_FREE), rect)
                if val == 1 and self.show_wall_icons:
                    self._blit_emoji(surf, WALL_ICONS[(r + c) % len(WALL_ICONS)], rect)
                elif val in self._badge_cache and CELL_SIZE >= 16:
                    b = self._badge_cache[val]
                    surf.blit(b, (rect[0] + (rect[2] - b.get_width()) // 2, rect[1] + (rect[3] - b.get_height()) // 2))
        self._static_maze_surf, self._maze_dirty = surf, False

    def _blit_emoji(self, target, icon: str, rect: tuple[int, int, int, int]):
        s = self._emoji_cache[icon]
        target.blit(s, (rect[0] + (rect[2] - s.get_width()) // 2, rect[1] + (rect[3] - s.get_height()) // 2 - 1))

    def get_window_size(self):
        return self.screen.get_size()

    def window_to_logical(self, x: int, y: int):
        w, h = self.get_window_size()
        return (x, y) if (w == 0 or h == 0) else (int(x * WIDTH / w), int(y * HEIGHT / h))

    def update_cell_size(self):
        global CELL_SIZE, EMOJI_FONT, WIDTH, HEIGHT
        w, h = self.get_window_size()
        CELL_SIZE = max(8, min(max(100, w - PANEL_WIDTH) // COLS, max(100, h) // ROWS))
        EMOJI_FONT = load_emoji_font(int(CELL_SIZE * 0.9))
        WIDTH, HEIGHT = COLS * CELL_SIZE + PANEL_WIDTH, ROWS * CELL_SIZE
        self.canvas = pygame.Surface((WIDTH, HEIGHT))
        self._rebuild_caches()

    def update_path_reveal(self):
        if not self.path or self.path_reveal_start is None:
            return
        expected = min(int((time.time() - self.path_reveal_start) * 35), len(self.path))
        if expected > len(self.reveal_path):
            seg = self.path[len(self.reveal_path):expected]
            self.reveal_path.extend(seg)
            self.reveal_path_set.update(seg)

    def draw_grid(self):
        key = (self._maze_dirty, self.start, self.goal, tuple(self.maze.checkpoints), len(self.visited), len(self.reveal_path), self._run_is_generator, self.batch_path_color, self.solver_generator is not None, WIDTH, HEIGHT)
        if key == self._last_grid_key:
            return
        if self._maze_dirty or self._static_maze_surf is None:
            self._rebuild_static_maze()
        self.canvas.blit(self._static_maze_surf, (0, 0))
        if self.solver_generator is not None:
            self.canvas.blit(self._dim_overlay, (0, 0))
        cs = CELL_SIZE - 1
        endpoints = {p for p in (self.start, self.goal, *self.maze.checkpoints) if p is not None}
        path_col = COLOR_PATH_BG if self._run_is_generator else self.batch_path_color
        for cells, col, icon, skip in ((self.visited, COLOR_VISITED_BG, EMOJI_VISITED, endpoints | self.reveal_path_set), (self.reveal_path, path_col, EMOJI_PATH, endpoints)):
            for r, c in cells:
                if (r, c) not in skip:
                    rect = (c * CELL_SIZE, r * CELL_SIZE, cs, cs)
                    pygame.draw.rect(self.canvas, col, rect)
                    self._blit_emoji(self.canvas, icon, rect)
        for idx, cp in enumerate(self.maze.checkpoints, start=1):
            rect = (cp[1] * CELL_SIZE, cp[0] * CELL_SIZE, cs, cs)
            pygame.draw.rect(self.canvas, COLOR_CHECKPOINT, rect)
            self._blit_emoji(self.canvas, EMOJI_CHECKPOINT, rect)
            badge = self._cp_num_cache.get(idx) or self._cp_num_cache.setdefault(idx, SMALL_FONT.render(str(idx), True, (255, 255, 255)))
            self.canvas.blit(badge, (rect[0] + 2, rect[1] + 1))
        for pos, base, icon in ((self.start, (20, 120, 20), EMOJI_START), (self.goal, (160, 20, 20), EMOJI_GOAL)):
            if pos is not None:
                rect = (pos[1] * CELL_SIZE, pos[0] * CELL_SIZE, cs, cs)
                pygame.draw.rect(self.canvas, base, rect)
                self._blit_emoji(self.canvas, icon, rect)
        self._last_grid_key = key

    def draw_panel(self):
        live_ms = int((time.time() - self.solver_start_time) * 1000) if self.solver_generator else self.solver_live_time_ms
        key = (self.current_algo, self.allow_diagonal, self.brush_idx, self._map_mode_idx, self.use_generator_mode, self.batch_path_color, len(self.maze.checkpoints), len(self.visited), len(self.reveal_path), self.last_cost, live_ms, self.status_message, tuple((a, tuple(self.last_stats[a].values())) for a in ALGOS if a in self.last_stats), HEIGHT)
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
            *[f"{ALGO_SHORT[a]}: {self.last_stats[a]['time_ms']}ms | c={self.last_stats[a].get('cost', 0)} | v={self.last_stats[a]['visited_count']} | p={self.last_stats[a]['path_len']}" if a in self.last_stats else f"{ALGO_SHORT[a]}: -" for a in ALGOS],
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
        self._last_grid_key = None
        self.path_reveal_start = self.solver_generator = self.solver_start_time = None

    def start_solver(self):
        if not self.start or not self.goal:
            return
        self._clear_run_state()
        self._run_is_generator = self.use_generator_mode
        solver, self.solver_start_time, cps = Solver(self.maze.grid), time.time(), list(self.maze.checkpoints)
        if self.use_generator_mode:
            self.solver_generator = solver.solve(self.start, self.goal, mode=self.current_algo, as_generator=True, allow_diagonal=self.allow_diagonal, checkpoints=cps)
            self.status_message = f"Đang chạy: {self.current_algo.upper()}..."
        else:
            t0 = time.perf_counter()
            visited_order, _, path = solver.solve(self.start, self.goal, mode=self.current_algo, as_generator=False, allow_diagonal=self.allow_diagonal, checkpoints=cps)
            ms, cost = round((time.perf_counter() - t0) * 1000, 3), round(solver.path_cost(path), 2)
            self.visited, self.path, self.last_cost = set(visited_order), path, cost
            self.path_reveal_start, self.solver_live_time_ms = time.time(), ms
            self.last_stats[self.current_algo] = {"time_ms": ms, "visited_count": len(self.visited), "path_len": len(self.path), "cost": cost}
            self.status_message = f"Xong! Chi phí = {cost}" if self.path else "Không tìm được đường đi"

    def update_solver(self):
        if not self.solver_generator:
            return
        try:
            self.visited.add(next(self.solver_generator))
        except StopIteration as e:
            res = e.value if isinstance(e.value, dict) else {}
            self.path, ms = res.get("path", []), res.get("time_ms", 0)
            cost = res.get("total_cost", round(Solver(self.maze.grid).path_cost(self.path), 2))
            self.last_cost, self.solver_live_time_ms, self.reveal_path = cost, ms, []
            self.last_stats[self.current_algo] = {"time_ms": ms, "visited_count": res.get("visited_count", len(self.visited)), "path_len": len(self.path), "cost": cost}
            self.reveal_path_set.clear()
            self.path_reveal_start, self.solver_generator, self.solver_start_time = time.time(), None, None
            self.status_message = f"Xong! Chi phí = {cost}" if self.path else "Không tìm được đường đi"

    def handle_mouse_logical(self, lx: int, ly: int, button: int):
        if self.solver_generator is not None or lx >= COLS * CELL_SIZE or button != 1:
            return
        r, c = ly // CELL_SIZE, lx // CELL_SIZE
        if self.maze.is_in_bounds(r, c):
            try:
                self.maze.toggle_wall(r, c) if self.brush_mode == "wall" else self.maze.set_terrain(r, c, BRUSH_TERRAIN[self.brush_mode])
                self._clear_run_state()
                self._maze_dirty, self.status_message = True, ""
            except ValueError as err:
                self.status_message = str(err)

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
            self.start = self.maze.get_start()
        if gl and gl != st:
            self.maze.set_goal(gl)
            self.goal = self.maze.get_goal()
        cp = self._nearest_valid(max(1, mid_r - 6), max(0, self.maze.cols // 2 - 1))
        if cp and cp not in (self.start, self.goal):
            self.maze.toggle_checkpoint(cp)
        self.status_message = "Demo địa hình! Space chạy, 1-3 đổi thuật toán, 8 đi chéo"

    def _process_events(self):
        algo_keys = {pygame.K_1: "bfs", pygame.K_2: "dfs", pygame.K_3: "greedy"}
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif ev.type == pygame.VIDEORESIZE:
                self.screen = pygame.display.set_mode((ev.w, ev.h), pygame.RESIZABLE)
                self.update_cell_size()
            elif ev.type == pygame.MOUSEBUTTONDOWN:
                lx, ly = self.window_to_logical(*ev.pos)
                if self._mode_setter in ("start", "goal", "checkpoint") and self.solver_generator is None:
                    try:
                        {"start": self.maze.set_start, "goal": self.maze.set_goal, "checkpoint": self.maze.toggle_checkpoint}[self._mode_setter]((ly // CELL_SIZE, lx // CELL_SIZE))
                        self.start, self.goal, self.status_message = self.maze.get_start(), self.maze.get_goal(), ""
                        self._clear_run_state()
                    except ValueError as err:
                        self.status_message = str(err)
                    self._mode_setter = None
                else:
                    self._mode_setter = None
                    self.handle_mouse_logical(lx, ly, ev.button)
            elif ev.type == pygame.KEYDOWN:
                k = ev.key
                if k in (pygame.K_s, pygame.K_g, pygame.K_p):
                    if self.solver_generator:
                        self.status_message = "Đợi chạy xong đã!"
                    else:
                        self._mode_setter = {pygame.K_s: "start", pygame.K_g: "goal", pygame.K_p: "checkpoint"}[k]
                        self.status_message = f"Click ô để đặt {self._mode_setter}..."
                elif k == pygame.K_x and not self.solver_generator:
                    self.maze.clear_checkpoints()
                    self._clear_run_state()
                    self.status_message = "Đã xóa toàn bộ Checkpoint"
                elif k == pygame.K_t:
                    self.brush_idx = (self.brush_idx + 1) % len(BRUSH_MODES)
                    self.status_message = f"Cọ vẽ: {BRUSH_MODES[self.brush_idx][1]}"
                elif k == pygame.K_c:
                    self._batch_color_idx = (self._batch_color_idx + 1) % len(BATCH_PATH_COLORS)
                    self.batch_path_color = BATCH_PATH_COLORS[self._batch_color_idx]
                    self._last_grid_key, self.status_message = None, f"Màu đường Batch #{self._batch_color_idx + 1}"
                elif k == pygame.K_r:
                    self.reset_all()
                elif k == pygame.K_w:
                    self.show_wall_icons, self._maze_dirty, self._last_grid_key = not self.show_wall_icons, True, None
                    self.status_message = "HIỆN vật thể" if self.show_wall_icons else "ẨN vật thể"
                elif k == pygame.K_SPACE:
                    self.start_solver()
                elif k in (pygame.K_8, pygame.K_m, pygame.K_b) or k in algo_keys:
                    if self.solver_generator:
                        self.status_message = "Không thể đổi khi đang chạy!"
                    elif k == pygame.K_8:
                        self.allow_diagonal = not self.allow_diagonal
                        self.status_message = f"Di chuyển: {'8 hướng (chéo)' if self.allow_diagonal else '4 hướng'}"
                    elif k == pygame.K_m:
                        self._map_mode_idx = (self._map_mode_idx + 1) % len(MAP_MODES)
                        self._apply_map_mode()
                        self.status_message = f"Bản đồ: {MAP_MODES[self._map_mode_idx].upper()}"
                    elif k == pygame.K_b:
                        self.use_generator_mode = not self.use_generator_mode
                        self.status_message = f"Chế độ: {'GENERATOR' if self.use_generator_mode else 'BATCH'}"
                    else:
                        self.current_algo = algo_keys[k]
                        self.status_message = f"Thuật toán: {self.current_algo.upper()}"

    def run(self):
        clock = pygame.time.Clock()
        while True:
            clock.tick(60)
            self._process_events()
            if self.solver_generator:
                self.update_solver()
            self.update_path_reveal()
            self.draw_grid()
            self.draw_panel()
            w, h = self.get_window_size()
            self.screen.blit(self.canvas if (w, h) == (WIDTH, HEIGHT) else pygame.transform.smoothscale(self.canvas, (w, h)), (0, 0))
            pygame.display.flip()


if __name__ == "__main__":
    gui = GUI()
    gui.load_weighted_demo()
    gui.run()
