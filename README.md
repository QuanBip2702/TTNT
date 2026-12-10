# AI Mini Project (CSE3050) — Maze Pathfinding Visualizer

Ứng dụng trực quan hóa và so sánh thực nghiệm **3 thuật toán tìm kiếm** trong học phần **Trí tuệ nhân tạo (CSE3050)**:
* **Tìm kiếm không có thông tin (Uninformed Search):** `BFS`, `DFS`
* **Tìm kiếm có thông tin (Heuristic Search):** `Greedy Best-First Search (GBFS)` — dùng khoảng cách **Manhattan** (4 hướng) và **Octile** (8 hướng)

Hỗ trợ bản đồ **đa địa hình có trọng số** (Đường `x1`, Cỏ `x3`, Bùn/kẹt xe `x6`, Tường cản), **di chuyển 4/8 hướng** (ngăn cắt góc) và **đi qua nhiều điểm trung gian (`Checkpoints`)**.

---

## 1. Yêu cầu môi trường & Cài đặt

* **Python:** 3.10 trở lên (khuyến nghị Python 3.13)
* **Thư viện:** `pygame` (bắt buộc để chạy giao diện), `pytest` và `ruff` (tùy chọn để chạy kiểm thử và kiểm tra mã nguồn)

```bash
pip3 install pygame pytest
```

---

## 2. Cách chạy chương trình Demo

Mở Terminal tại thư mục dự án và chạy:
```bash
python3 main.py
```

Khi khởi động, chương trình mở sẵn kịch bản **Bản đồ địa hình có trọng số (`WEIGHTED`)** gồm `Start` (🤖), `Goal` (🎯) và 1 `Checkpoint #1` (🚩) để bạn bấm `Space` chạy thử và so sánh ngay 3 thuật toán.

---

## 3. Hướng dẫn phím điều khiển

| Phím / Thao tác | Chức năng |
| :--- | :--- |
| **`1` / `2` / `3`** | Chọn thuật toán: `1: BFS`, `2: DFS`, `3: Greedy (GBFS)` |
| **`Space`** | Chạy tìm đường |
| **`8`** | Bật / tắt chế độ đi chéo **8 hướng** (mặc định: 4 hướng) |
| **`T`** | Đổi cọ vẽ chuột trái (`Tường` / `Cỏ x3` / `Bùn x6` / `Đường x1`) |
| **Click chuột trái** | Vẽ / xóa địa hình lên ô theo cọ hiện tại |
| **`S` / `G` / `P` + Click** | Đặt vị trí `Start` (🤖), `Goal` (🎯), hoặc thêm/bỏ `Checkpoint` (🚩) |
| **`X`** | Xóa toàn bộ `Checkpoint` |
| **`M`** | Đổi kiểu bản đồ (`PRIM` / `WEIGHTED` / `EMPTY`) |
| **`B`** | Chuyển chế độ chạy `Generator` (hoạt ảnh) / `Batch` (tức thì) |
| **`C`** | Đổi bảng màu đường đi của chế độ `Batch` |
| **`W`** | Ẩn / hiện icon vật thể trên tường |
| **`R`** | Tạo lại bản đồ mới và đặt lại trạng thái |

---

## 4. Cấu trúc dự án & Chạy kiểm thử

* `maze.py`: Lớp `Maze` quản lý lưới trọng số, `Checkpoints`, và các bộ sinh bản đồ (`generate_prim`, `generate_weighted_terrain`, `generate_random`, `generate_empty`).
* `solver.py`: Lớp `Solver` cài đặt 3 thuật toán (`BFS`, `DFS`, `Greedy`) trên mảng 1D đệm viền sentinel, hỗ trợ 4/8 hướng và đa điểm trung gian.
* `main.py`: Giao diện Pygame (`GUI`) trực quan hóa lưới, hoạt ảnh và bảng so sánh thông số (`time_ms`, `cost`, `visited_count`, `path_len`).
* `tests/test_maze_solver_gui.py`: Bộ kiểm thử tự động (`80` test case) kiểm tra bất biến, hoàn chỉnh, chặn cắt góc và thao tác GUI.
* `BAO_CAO_MINI_PROJECT.md`: Tài liệu báo cáo chi tiết chuẩn học phần `CSE3050`.

Chạy toàn bộ bộ kiểm thử tự động:
```bash
python3 -m pytest -v
```
