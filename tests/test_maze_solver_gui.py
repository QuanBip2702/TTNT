import os
import random
from collections import deque

import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import main
from maze import Maze
from solver import Solver


def _free_cells(grid):
    return [
        (r, c)
        for r in range(len(grid))
        for c in range(len(grid[0]))
        if grid[r][c] == 0
    ]


def _consume_generator(gen):
    visited = []
    try:
        while True:
            visited.append(next(gen))
    except StopIteration as e:
        return visited, e.value


# ============================================================================
# Property-based tests (over randomized grids, dimensions, and seeds)
# ============================================================================


@pytest.mark.parametrize("rows,cols", [(1, 1), (1, 10), (10, 1), (5, 7), (25, 35)])
@pytest.mark.parametrize("seed", [0, 1, 7, 42, 99])
def test_property_prim_spanning_tree(rows, cols, seed):
    """Invariant: generate_prim(R, C) always produces a connected acyclic tree of 0-cells."""
    random.seed(seed)
    m = Maze(rows, cols)
    assert len(m.grid) == rows
    assert all(len(row) == cols for row in m.grid)

    free = set(_free_cells(m.grid))
    assert len(free) >= 1
    assert all(m.grid[r][c] in (0, 1) for r in range(rows) for c in range(cols))

    # Count undirected edges among 0-cells
    edges = sum(
        1
        for r, c in free
        for dr, dc in ((1, 0), (0, 1))
        if (r + dr, c + dc) in free
    )
    assert edges == len(free) - 1  # Acyclic tree property

    # BFS connectivity check
    root = next(iter(free))
    q = deque([root])
    seen = {root}
    while q:
        r, c = q.popleft()
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nb = (r + dr, c + dc)
            if nb in free and nb not in seen:
                seen.add(nb)
                q.append(nb)
    assert seen == free


@pytest.mark.parametrize("seed", range(15))
def test_property_solver_validity_completeness_optimality(seed):
    """Invariants: path validity, completeness agreement, and shortest-path optimality."""
    random.seed(seed)
    m = Maze(12, 16)
    if seed % 3 == 0:
        m.generate_random(density=0.28)
    elif seed % 3 == 1:
        m.generate_empty()
    # else keep Prim

    free = _free_cells(m.grid)
    if not free:
        return
    start = free[0]
    goal = free[-1]
    solver = Solver(m.grid)

    results = {}
    for algo in ("bfs", "dfs", "greedy"):
        visited, parent, path = solver.solve(start, goal, mode=algo, as_generator=False)
        results[algo] = (visited, parent, path)

        # Visited uniqueness & validity
        assert len(visited) == len(set(visited))
        for r, c in visited:
            assert 0 <= r < m.rows and 0 <= c < m.cols
            assert m.grid[r][c] == 0

        if path:
            assert path[0] == start
            assert path[-1] == goal
            assert len(path) == len(set(path))
            for r, c in path:
                assert 0 <= r < m.rows and 0 <= c < m.cols
                assert m.grid[r][c] == 0
            for i in range(len(path) - 1):
                dr = abs(path[i][0] - path[i + 1][0])
                dc = abs(path[i][1] - path[i + 1][1])
                assert dr + dc == 1
                assert parent[path[i + 1]] == path[i]

        # Generator vs Batch exact equivalence
        gen_visited, gen_res = _consume_generator(
            solver.solve(start, goal, mode=algo, as_generator=True)
        )
        assert gen_visited == visited
        assert gen_res["visited_order"] == visited
        assert gen_res["path"] == path
        assert gen_res["visited_count"] == len(visited)

    # Completeness: all 3 algorithms must agree on reachability
    reachability = {bool(results[a][2]) for a in results}
    assert len(reachability) == 1

    # BFS guarantees shortest hop-count path length among unweighted moves
    if results["bfs"][2]:
        opt_len = len(results["bfs"][2])
        assert len(results["dfs"][2]) >= opt_len
        assert len(results["greedy"][2]) >= opt_len


@pytest.mark.parametrize("algo", ["bfs", "dfs", "greedy"])
def test_property_edge_inputs(algo):
    """Invariant: invalid/boundary start/goal never crash and start==goal returns [start]."""
    grid = [[0, 1], [0, 0]]
    s = Solver(grid)

    assert s.solve((0, 0), (0, 0), mode=algo, as_generator=False)[2] == [(0, 0)]
    assert s.solve((0, 1), (1, 1), mode=algo, as_generator=False) == ([], {}, [])
    assert s.solve((-1, 0), (1, 1), mode=algo, as_generator=False) == ([], {}, [])
    assert s.solve(None, (1, 1), mode=algo, as_generator=False) == ([], {}, [])


# ============================================================================
# Bug regression tests (turning every discovered bug/counterexample into a test)
# ============================================================================


def test_bug_maze_non_positive_dimensions_raise_clear_value_error():
    """Bug: Maze(0, 0) previously crashed inside random.randint with empty range."""
    with pytest.raises(ValueError, match=">= 1"):
        Maze(0, 0)
    with pytest.raises(ValueError, match=">= 1"):
        Maze(-3, 5)


def test_bug_toggle_wall_negative_index_and_start_goal_protection():
    """Bug: toggle_wall(-1, 0) silently wrapped around; toggling start/goal broke invariant."""
    m = Maze(5, 5)
    m.generate_empty()
    m.set_start((0, 0))
    m.set_goal((4, 4))

    with pytest.raises(ValueError):
        m.toggle_wall(-1, 0)
    with pytest.raises(ValueError):
        m.toggle_wall(0, 0)
    with pytest.raises(ValueError):
        m.toggle_wall(4, 4)


def test_bug_regenerate_maze_resets_stale_start_goal():
    """Bug: generate_* left stale start/goal pointing onto walls."""
    m = Maze(10, 10)
    m.generate_empty()
    m.set_start((0, 0))
    m.set_goal((9, 9))
    m.generate_prim()
    assert m.start is None and m.goal is None


def test_bug_gui_enforces_start_not_equal_goal():
    """Bug: GUI previously allowed setting start == goal bypassing Maze.set_start/set_goal."""
    gui = main.GUI()
    free = _free_cells(gui.maze.grid)
    pos = free[0]
    gui.maze.set_start(pos)
    gui.start = gui.maze.get_start()
    with pytest.raises(ValueError):
        gui.maze.set_goal(pos)


def test_bug_gui_blocks_wall_toggle_during_active_solver():
    """Bug: Clicking grid while solver_generator is active mutated grid mid-search."""
    gui = main.GUI()
    free = _free_cells(gui.maze.grid)
    gui.start, gui.goal = free[0], free[-1]
    gui.use_generator_mode = True
    gui.start_solver()
    assert gui.solver_generator is not None

    target = free[1] if len(free) > 2 and free[1] != gui.goal else None
    if target:
        before = gui.maze.grid[target[0]][target[1]]
        lx = target[1] * main.CELL_SIZE + 1
        ly = target[0] * main.CELL_SIZE + 1
        gui.handle_mouse_logical(lx, ly, 1)
        assert gui.maze.grid[target[0]][target[1]] == before


def test_bug_gui_generator_preserves_visited_and_measures_compute_time():
    """Bug: Generator mode cleared self.visited at completion and counted frame sleep in time_ms."""
    gui = main.GUI()
    free = _free_cells(gui.maze.grid)
    gui.start, gui.goal = free[0], free[-1]
    gui.use_generator_mode = True
    gui.start_solver()

    while gui.solver_generator is not None:
        gui.update_solver()

    assert len(gui.visited) > 0
    st = gui.last_stats[gui.current_algo]
    assert st["visited_count"] == len(gui.visited)
    assert st["path_len"] == len(gui.path)
    assert st["time_ms"] >= 0


def test_bug_gui_batch_mode_measures_non_hardcoded_stats():
    """Bug: Batch mode recorded hardcoded time_ms=0 instead of measuring execution time."""
    gui = main.GUI()
    free = _free_cells(gui.maze.grid)
    gui.start, gui.goal = free[0], free[-1]
    gui.use_generator_mode = False
    gui.start_solver()
    st = gui.last_stats[gui.current_algo]
    assert st["visited_count"] > 0
    assert st["path_len"] > 0
    assert isinstance(st["time_ms"], (int, float)) and st["time_ms"] >= 0


def test_bug_solver_generator_time_excludes_frame_sleep():
    """Bug: Generator mode previously measured animation frame sleep time as algorithm time_ms."""
    import time

    m = Maze(10, 10)
    m.generate_empty()
    s = Solver(m.grid)
    gen = s.solve((0, 0), (9, 9), mode="bfs", as_generator=True)
    next(gen)
    time.sleep(0.05)  # simulate 50ms GUI pause between frames
    _, res = _consume_generator(gen)
    assert res["time_ms"] < 25


def test_bug_gui_mouse_start_goal_prevents_equal_positions():
    """Bug: GUI mouse placement bypassed Maze.set_start/set_goal allowing start == goal."""
    gui = main.GUI()
    r, c = _free_cells(gui.maze.grid)[0]
    pos = (c * main.CELL_SIZE + 1, r * main.CELL_SIZE + 1)

    for key in (main.pygame.K_s, main.pygame.K_g):
        main.pygame.event.post(main.pygame.event.Event(main.pygame.KEYDOWN, key=key))
        main.pygame.event.post(
            main.pygame.event.Event(main.pygame.MOUSEBUTTONDOWN, pos=pos, button=1)
        )
    gui._process_events()
    assert gui.start == (r, c)
    assert gui.goal != gui.start


def test_batch_mode_uses_distinct_high_contrast_path_color():
    """Batch mode should render path cells with a distinct high-contrast color."""
    import time

    assert main.COLOR_PATH_BATCH_BG != main.COLOR_PATH_BG
    gui = main.GUI()
    free = _free_cells(gui.maze.grid)
    gui.start, gui.goal = free[0], free[-1]
    gui.use_generator_mode = False
    gui.start_solver()

    # Reveal full path and settle animation
    gui.path_reveal_start = time.time() - 10.0
    gui.update_path_reveal()
    old_t = time.time() - 1.0
    gui.anim_path_time = {c: old_t for c in gui.reveal_path}
    gui.draw_grid()

    mid_cell = next(c for c in gui.reveal_path if c not in (gui.start, gui.goal))
    px_color = gui.canvas.get_at((mid_cell[1] * main.CELL_SIZE + 1, mid_cell[0] * main.CELL_SIZE + 1))[:3]
    assert px_color == main.COLOR_PATH_BATCH_BG

    # Pressing C should cycle batch_path_color
    before_color = gui.batch_path_color
    main.pygame.event.post(main.pygame.event.Event(main.pygame.KEYDOWN, key=main.pygame.K_c))
    gui._process_events()
    assert gui.batch_path_color != before_color


def test_bug_gui_keydown_1_to_4_while_running_does_not_drop_other_events():
    """Bug: Pressing 1-4 while solver running used `break` instead of ignoring only that key."""
    gui = main.GUI()
    free = _free_cells(gui.maze.grid)
    gui.start, gui.goal = free[0], free[-1]
    gui.use_generator_mode = True
    gui.start_solver()

    # Post two events: K_1 (blocked while running) followed by K_w (toggle wall icons)
    before_icons = gui.show_wall_icons
    main.pygame.event.post(main.pygame.event.Event(main.pygame.KEYDOWN, key=main.pygame.K_1))
    main.pygame.event.post(main.pygame.event.Event(main.pygame.KEYDOWN, key=main.pygame.K_w))
    gui._process_events()
    assert gui.show_wall_icons is (not before_icons)


# ============================================================================
# Direction 3 tests (Weighted terrain, 8-direction + Octile, Checkpoints, GUI)
# ============================================================================


def test_greedy_explores_fewer_nodes_than_bfs_and_handles_trap():
    """Greedy (GBFS) visits fewer nodes than BFS on weighted map and escapes wall traps safely."""
    m = Maze(25, 35)
    m.generate_weighted_terrain()
    s = Solver(m.grid)
    start, goal = (12, 2), (12, 32)

    for diag in (False, True):
        v_g, _, p_g = s.solve(start, goal, mode="greedy", allow_diagonal=diag)
        v_bfs, _, p_bfs = s.solve(start, goal, mode="bfs", allow_diagonal=diag)

        assert p_g[0] == start and p_g[-1] == goal
        assert p_bfs[0] == start and p_bfs[-1] == goal
        assert len(v_g) < len(v_bfs)

        gen_v, gen_res = _consume_generator(
            s.solve(start, goal, mode="greedy", as_generator=True, allow_diagonal=diag)
        )
        assert gen_v == v_g
        assert gen_res["path"] == p_g

    assert s.run_greedy(start, goal)[2] == s.solve(start, goal, mode="greedy")[2]
    gv, gres = _consume_generator(s.solve_greedy_generator(start, goal))
    assert gv == s.run_greedy(start, goal)[0]
    assert gres["path"] == s.run_greedy(start, goal)[2]

    # Dead-end wall trap: graph search with closed must find detour without looping
    trap_grid = [
        [0, 0, 1, 0],
        [0, 0, 1, 0],
        [0, 0, 0, 0],
    ]
    st = Solver(trap_grid)
    _, _, trap_path = st.solve((0, 0), (0, 3), mode="greedy")
    assert trap_path[0] == (0, 0) and trap_path[-1] == (0, 3)


def test_diagonal_8dir_shorter_and_blocks_corner_cutting():
    """8-dir allows shorter diagonal paths while blocking corner cutting between diagonal walls."""
    import math

    m = Maze(6, 6)
    m.generate_empty()
    s = Solver(m.grid)
    _, _, p_bfs = s.solve((0, 0), (5, 5), mode="bfs", allow_diagonal=True)
    _, _, p_g = s.solve((0, 0), (5, 5), mode="greedy", allow_diagonal=True)

    expected_cost = 5 * math.sqrt(2)
    assert s.path_cost(p_bfs) == pytest.approx(expected_cost, rel=1e-4)
    assert s.path_cost(p_g) == pytest.approx(expected_cost, rel=1e-4)

    # Diagonal wall barrier: must NOT cut corners
    blocked_grid = [[0, 1], [1, 0]]
    sb = Solver(blocked_grid)
    for algo in ("bfs", "dfs", "greedy"):
        _, _, p = sb.solve((0, 0), (1, 1), mode=algo, allow_diagonal=True)
        assert p == []


def test_checkpoints_multi_waypoint_path():
    """solve(..., checkpoints=...) visits all checkpoints in order or returns [] if unreachable."""
    m = Maze(8, 8)
    m.generate_empty()
    s = Solver(m.grid)
    start, goal = (0, 0), (7, 7)
    cps = [(0, 4), (4, 4)]

    for algo in ("bfs", "greedy"):
        visited, _, path = s.solve(start, goal, mode=algo, checkpoints=cps)
        assert path[0] == start and path[-1] == goal
        assert (0, 4) in path and (4, 4) in path
        assert path.index((0, 4)) < path.index((4, 4))
        assert len(visited) == len(set(visited))

    visited, _, path = s.solve(start, goal, mode="greedy", checkpoints=cps)
    gen_v, gen_res = _consume_generator(
        s.solve(start, goal, mode="greedy", as_generator=True, checkpoints=cps)
    )
    assert gen_v == visited
    assert gen_res["path"] == path
    assert gen_res["total_cost"] == pytest.approx(round(s.path_cost(path), 2), abs=1e-2)

    # Wall off one checkpoint -> impossible
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        m.grid[4 + dr][4 + dc] = 1
    s2 = Solver(m.grid)
    _, _, blocked_path = s2.solve(start, goal, mode="greedy", checkpoints=cps)
    assert blocked_path == []


def test_maze_weighted_terrain_and_checkpoints_api():
    """Maze supports set_terrain, toggle_checkpoint, clear_checkpoints, and generate_weighted_terrain."""
    m = Maze(25, 35)
    m.generate_weighted_terrain()
    vals = {cell for row in m.grid for cell in row}
    assert vals.issuperset({0, 1, 2, 3})
    assert m.start is None and m.goal is None and m.checkpoints == []

    m.generate_empty()
    m.set_terrain(2, 2, 2)
    m.set_terrain(2, 3, 3)
    assert m.grid[2][2] == 2 and m.grid[2][3] == 3

    m.set_start((0, 0))
    m.set_goal((4, 4))
    m.toggle_checkpoint((2, 2))
    assert m.checkpoints == [(2, 2)]

    with pytest.raises(ValueError):
        m.set_terrain(0, 0, 1)
    with pytest.raises(ValueError):
        m.set_terrain(2, 2, 1)
    with pytest.raises(ValueError):
        m.toggle_wall(2, 2)

    m.clear_checkpoints()
    assert m.checkpoints == []


def test_gui_direction3_controls():
    """GUI supports K_8 (diagonal), K_t (brush), K_p + click (checkpoint), K_x (clear), K_m (map)."""
    gui = main.GUI()
    assert gui.allow_diagonal is False
    assert gui.brush_mode == "wall"

    # Toggle 8-dir and cycle brush
    main.pygame.event.post(main.pygame.event.Event(main.pygame.KEYDOWN, key=main.pygame.K_8))
    main.pygame.event.post(main.pygame.event.Event(main.pygame.KEYDOWN, key=main.pygame.K_t))
    gui._process_events()
    assert gui.allow_diagonal is True
    assert gui.brush_mode != "wall"

    # Toggle checkpoint via K_p + mouse click
    free = _free_cells(gui.maze.grid)
    cp = free[2]
    pos = (cp[1] * main.CELL_SIZE + 1, cp[0] * main.CELL_SIZE + 1)
    main.pygame.event.post(main.pygame.event.Event(main.pygame.KEYDOWN, key=main.pygame.K_p))
    main.pygame.event.post(main.pygame.event.Event(main.pygame.MOUSEBUTTONDOWN, pos=pos, button=1))
    gui._process_events()
    assert cp in gui.maze.checkpoints

    # Clear checkpoints with K_x
    main.pygame.event.post(main.pygame.event.Event(main.pygame.KEYDOWN, key=main.pygame.K_x))
    gui._process_events()
    assert gui.maze.checkpoints == []

    # Cycle map mode with K_m to weighted terrain
    main.pygame.event.post(main.pygame.event.Event(main.pygame.KEYDOWN, key=main.pygame.K_m))
    gui._process_events()
    vals = {cell for row in gui.maze.grid for cell in row}
    assert 2 in vals or 3 in vals


# ============================================================================
# 3-Algorithm Suite tests (BFS, DFS, Greedy + removed A*/UCS/Dijkstra check)
# ============================================================================


def test_removed_algorithms_raise_value_error():
    """Removed modes (astar, a*, dijkstra, ucs) must raise ValueError."""
    s = Solver([[0, 0]])
    for removed in ("astar", "a*", "dijkstra", "ucs"):
        with pytest.raises(ValueError, match="Unknown solver mode"):
            s.solve((0, 0), (0, 1), mode=removed)


def test_gui_supports_3_algos_bfs_dfs_greedy_and_weighted_demo():
    """GUI maps K_1..K_3 -> bfs/dfs/greedy and loads weighted demo cleanly."""
    gui = main.GUI()
    for key, expected in (
        (main.pygame.K_1, "bfs"),
        (main.pygame.K_2, "dfs"),
        (main.pygame.K_3, "greedy"),
    ):
        main.pygame.event.post(main.pygame.event.Event(main.pygame.KEYDOWN, key=key))
        gui._process_events()
        assert gui.current_algo == expected

    for algo in ("bfs", "dfs", "greedy"):
        gui.last_stats[algo] = {"time_ms": 0.1, "visited_count": 10, "path_len": 5, "cost": 5.0}
    gui.draw_panel()
    assert gui._panel_surf is not None

    gui.load_weighted_demo()
    assert gui.start is not None and gui.goal is not None
    assert len(gui.maze.checkpoints) == 1
    _, _, demo_path = Solver(gui.maze.grid).solve(
        gui.start, gui.goal, mode="greedy", checkpoints=gui.maze.checkpoints
    )
    assert len(demo_path) > 0


# ============================================================================
# Newly discovered counterexamples & formal invariant property tests
# ============================================================================


def test_bug_solver_handles_arbitrary_negative_or_large_terrain_values():
    """Bug: Negative or >255 terrain codes crashed bytearray construction in Solver."""
    s = Solver([[0, -1, 99], [0, 0, 0]])
    for algo in ("bfs", "dfs", "greedy"):
        _, _, path = s.solve((0, 0), (1, 2), mode=algo)
        assert path[0] == (0, 0) and path[-1] == (1, 2)


def test_bug_gui_blocks_start_goal_checkpoint_mutation_during_active_solver():
    """Bug: K_s/K_g/K_p + click during active solver_generator mutated endpoints mid-search."""
    gui = main.GUI()
    gui.load_weighted_demo()
    gui.use_generator_mode = True
    gui.start_solver()
    assert gui.solver_generator is not None

    old_start, old_goal, old_cps = gui.start, gui.goal, list(gui.maze.checkpoints)
    free = _free_cells(gui.maze.grid)
    target = next(c for c in free if c not in (old_start, old_goal, *old_cps))
    pos = (target[1] * main.CELL_SIZE + 1, target[0] * main.CELL_SIZE + 1)

    for key in (main.pygame.K_s, main.pygame.K_g, main.pygame.K_p):
        main.pygame.event.post(main.pygame.event.Event(main.pygame.KEYDOWN, key=key))
        main.pygame.event.post(main.pygame.event.Event(main.pygame.MOUSEBUTTONDOWN, pos=pos, button=1))
    gui._process_events()

    assert gui.start == old_start
    assert gui.goal == old_goal
    assert gui.maze.checkpoints == old_cps


def test_bug_gui_clears_stale_path_when_editing_grid():
    """Bug: Editing a cell after Batch solve left stale path/visited rendered over new walls."""
    import time

    gui = main.GUI()
    gui.load_weighted_demo()
    gui.use_generator_mode = False
    gui.start_solver()
    gui.path_reveal_start = time.time() - 10.0
    gui.update_path_reveal()

    mid = next(c for c in gui.reveal_path if c not in (gui.start, gui.goal, *gui.maze.checkpoints))
    gui.handle_mouse_logical(mid[1] * main.CELL_SIZE + 1, mid[0] * main.CELL_SIZE + 1, 1)
    assert gui.path == []
    assert gui.visited == set()


def test_property_backtracking_checkpoint_path_and_parent_tree_counterexample():
    """Invariant: Checkpoints handle backtracking walks while single-parent dict cannot reconstruct non-simple paths."""
    m = Maze(1, 5)
    m.generate_empty()
    s = Solver(m.grid)
    _, parent, path = s.solve((0, 0), (0, 1), mode="bfs", checkpoints=[(0, 4)])
    assert path == [(0, 0), (0, 1), (0, 2), (0, 3), (0, 4), (0, 3), (0, 2), (0, 1)]
    assert Solver.get_path(parent, (0, 1)) == [(0, 0), (0, 1)]


@pytest.mark.parametrize("seed", range(15))
def test_property_8dir_no_corner_cutting_and_completeness(seed):
    """Invariant: 8-dir BFS/DFS/Greedy agree on reachability, avoid corner cutting, and BFS is min-step."""
    random.seed(seed)
    grid = [[random.choice([0, 0, 0, 1, 2, 3]) for _ in range(12)] for _ in range(10)]
    grid[0][0] = 0
    grid[9][11] = 0
    s = Solver(grid)

    results = {}
    for algo in ("bfs", "dfs", "greedy"):
        _, _, path = s.solve((0, 0), (9, 11), mode=algo, allow_diagonal=True)
        results[algo] = path
        if path:
            assert path[0] == (0, 0) and path[-1] == (9, 11)
            assert s.path_cost(path) >= 0.0
            for i in range(len(path) - 1):
                r1, c1 = path[i]
                r2, c2 = path[i + 1]
                dr, dc = r2 - r1, c2 - c1
                assert max(abs(dr), abs(dc)) == 1
                assert grid[r2][c2] != 1
                if dr != 0 and dc != 0:
                    assert grid[r1 + dr][c1] != 1
                    assert grid[r1][c1 + dc] != 1

    assert len({bool(p) for p in results.values()}) == 1
    if results["bfs"]:
        assert len(results["bfs"]) <= len(results["dfs"])
        assert len(results["bfs"]) <= len(results["greedy"])
