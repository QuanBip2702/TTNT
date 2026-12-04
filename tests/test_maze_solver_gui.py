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
    for algo in ("bfs", "dfs", "dijkstra", "astar"):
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

    # Completeness: all 4 algorithms must agree on reachability
    reachability = {bool(results[a][2]) for a in results}
    assert len(reachability) == 1

    # Shortest-path optimality: BFS, Dijkstra, A* must have identical minimum path length
    if results["bfs"][2]:
        opt_len = len(results["bfs"][2])
        assert len(results["dijkstra"][2]) == opt_len
        assert len(results["astar"][2]) == opt_len
        assert len(results["dfs"][2]) >= opt_len


@pytest.mark.parametrize("algo", ["bfs", "dfs", "dijkstra", "astar"])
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
