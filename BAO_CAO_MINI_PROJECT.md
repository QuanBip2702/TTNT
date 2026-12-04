# BÁO CÁO MINI PROJECT
## Môn học: Cấu trúc dữ liệu và Giải thuật (CTDL&GT)

**Tên chủ đề:** Trực quan hóa các thuật toán tìm đường trong mê cung (*Maze Pathfinding Visualizer*)  
**Ngôn ngữ & Thư viện:** Python 3, Pygame  
**Mã nguồn dự án:** [maze.py](./maze.py), [solver.py](./solver.py), [main.py](./main.py)

---

## CHƯƠNG 1. GIỚI THIỆU ĐỀ TÀI

### 1.1. Đặt vấn đề và Bài toán cần giải quyết
Bài toán tìm đường đi (*Pathfinding*) trên không gian lưới 2 chiều là một trong những bài toán kinh điển và có tính ứng dụng cao trong khoa học máy tính (điều hướng robot, bản đồ số, trí tuệ nhân tạo trong trò chơi, định tuyến mạng).

Phát biểu bài toán:
* Cho một bản đồ mê cung biểu diễn dưới dạng ma trận lưới kích thước $R \times C$ (mặc định $25 \times 35$ ô).
* Mỗi ô $(r, c)$ mang một trong hai trạng thái: **ô đường đi (`0`)** hoặc **ô tường/chướng ngại vật (`1`)**.
* Cho trước điểm xuất phát `Start` $= (r_s, c_s)$ và điểm đích `Goal` $= (r_g, c_g)$ đều là ô đường đi.
* Từ một ô, tác nhân được phép di chuyển sang tối đa 4 ô lân cận theo chiều ngang hoặc dọc (lên, xuống, trái, phải) nếu ô đó nằm trong biên và không phải tường.
* **Yêu cầu:** Tìm một đường đi hợp lệ từ `Start` đến `Goal` bằng các thuật toán **BFS**, **DFS**, **Dijkstra** và **A\***, đồng thời trực quan hóa từng bước duyệt để đo lường và so sánh hiệu năng (số ô đã duyệt, độ dài đường đi, thời gian thực thi).

### 1.2. Nội dung thực hiện
Dự án được xây dựng gồm 3 phần chính:
1. **Mô hình hóa và sinh mê cung (`Maze`):** Thiết lập lưới 2D, kiểm tra tính hợp lệ của tọa độ và cài đặt các phương thức tạo bản đồ (thuật toán Prim ngẫu nhiên, sinh tường theo mật độ xác suất, lưới trống, đặt/xóa tường thủ công).
2. **Cài đặt bộ giải thuật tìm đường (`Solver`):** Cài đặt 4 thuật toán (BFS, DFS, Dijkstra, A\*) với hai chế độ chạy song song: **Generator** (trả về từng bước bằng `yield` phục vụ hoạt ảnh) và **Batch** (chạy một lần trả về kết quả tức thì).
3. **Giao diện đồ họa tương tác (`GUI`):** Sử dụng thư viện `pygame` để vẽ lưới, hiệu ứng chuyển màu, hoạt ảnh đường đi, bảng điều khiển thông tin và bảng thống kê so sánh kết quả giữa các thuật toán.

### 1.3. Ý nghĩa của đề tài
* **Về mặt học thuật:** Giúp người học nắm vững bản chất của các cấu trúc dữ liệu cốt lõi như **Hàng đợi (`deque`)**, **Ngăn xếp (`list`)**, **Hàng đợi ưu tiên (`heapq`)**, **Bảng băm (`dict`, `set`)** và **Mảng 2 chiều**, thấy rõ cách cấu trúc dữ liệu quyết định hành vi duyệt đồ thị của từng thuật toán.
* **Về mặt trực quan hóa:** Biến các khái niệm trừu tượng (duyệt theo lớp, quay lui, lan truyền chi phí, hàm heuristic) thành hình ảnh động trực quan, giúp dễ dàng nhận ra sự khác biệt giữa tìm kiếm mù (*uninformed search*) và tìm kiếm có thông tin (*informed search*).

---

## CHƯƠNG 2. DỮ LIỆU VÀ CÁCH THU THẬP / SINH DỮ LIỆU

### 2.1. Mô tả cấu trúc dữ liệu sử dụng
Dự án không sử dụng tập dữ liệu tĩnh từ tệp bên ngoài (CSV/JSON) mà sử dụng **dữ liệu cấu trúc lưới được biểu diễn trực tiếp trong bộ nhớ**:

| Thành phần | Kiểu dữ liệu | Ý nghĩa |
| :--- | :--- | :--- |
| `grid` | `List[List[int]]` | Ma trận $25 \times 35$ (`ROWS = 25, COLS = 35`), giá trị `0` là đường đi, `1` là tường. |
| `start`, `goal` | `Tuple[int, int]` | Tọa độ `(hàng, cột)` của điểm xuất phát và điểm đích. |
| `visited_order` | `List[Tuple[int, int]]` | Danh sách các ô theo đúng thứ tự thuật toán đã mở rộng/duyệt qua. |
| `parent` | `Dict[Cell, Optional[Cell]]` | Bảng băm lưu cha của mỗi ô để truy vết ngược đường đi từ `goal` về `start`. |
| `path` | `List[Tuple[int, int]]` | Danh sách các ô tạo thành đường đi hoàn chỉnh từ `start` đến `goal`. |

### 2.2. Nguồn và Cách tạo dữ liệu
Dữ liệu đầu vào được tạo ra theo 2 cơ chế kết hợp:
1. **Sinh dữ liệu tự động (Procedural Generation):**
   * **Thuật toán Prim ngẫu nhiên (`Maze.generate_prim`):** Khởi tạo toàn bộ lưới là tường (`1`), chọn ngẫu nhiên một ô mở (`0`), sau đó duy trì danh sách các ô tường biên và mở dần những ô chỉ có đúng `1` ô hàng xóm đang mở. Cách này tạo ra mê cung liên thông, có nhiều ngã rẽ và ngõ cụt, rất phù hợp để kiểm chứng khả năng tìm đường của các thuật toán.
   * **Sinh ngẫu nhiên theo mật độ (`Maze.generate_random`):** Mỗi ô có xác suất `density = 0.28` trở thành tường.
   * **Lưới trống (`Maze.generate_empty`):** Toàn bộ các ô đều có giá trị `0`.
2. **Dữ liệu tương tác từ người dùng (Interactive Input):**
   * Người dùng nhấp chuột trái trực tiếp lên lưới để thêm hoặc xóa tường (`Maze.toggle_wall`).
   * Người dùng nhấn phím `S` hoặc `G` rồi click chuột để chỉ định vị trí `Start` và `Goal` tùy ý (`is_valid_cell` kiểm tra ô không vượt biên và không trùng tường).

---

## CHƯƠNG 3. CƠ SỞ LÝ THUYẾT VÀ GIẢI THUẬT

### 3.1. Mô hình hóa lưới thành đồ thị
Mê cung kích thước $R \times C$ được mô hình hóa thành đồ thị vô hướng không trọng số $G = (V, E)$:
* Tập đỉnh $V$: gồm các ô $(r, c)$ thỏa mãn $0 \le r < R$, $0 \le c < C$ và `grid[r][c] == 0`.
* Tập cạnh $E$: tồn tại cạnh nối giữa $(r, c)$ và $(r', c')$ nếu cả hai đều thuộc $V$ và khoảng cách Manhattan giữa chúng bằng $1$ (4 hướng: lên `(-1, 0)`, xuống `(1, 0)`, trái `(0, -1)`, phải `(0, 1)`).
* Do đồ thị có bậc tối đa của mỗi đỉnh là $4$, số cạnh $|E| \le 4|V|$, tức $O(|V|)$.

### 3.2. Thuật toán tìm kiếm theo chiều rộng (BFS)
* **Nguyên lý:** Xuất phát từ `start`, BFS thăm tất cả các đỉnh ở khoảng cách $1$, rồi đến khoảng cách $2$, $3$, ... theo từng lớp đồng tâm.
* **Cấu trúc dữ liệu:** Sử dụng **Hàng đợi FIFO** (`collections.deque`) để lưu các đỉnh chờ mở rộng, kết hợp `visited_set` (`set`) để tránh thăm lặp và `parent` (`dict`) để lưu vết.
* **Tính chất:** Do trọng số mỗi bước bằng $1$, BFS **luôn đảm bảo tìm được đường đi ngắn nhất** ngay lần đầu tiên chạm tới `goal`.
* **Độ phức tạp:** Thời gian $O(|V| + |E|) = O(R \cdot C)$; Không gian $O(|V|)$.

### 3.3. Thuật toán tìm kiếm theo chiều sâu (DFS)
* **Nguyên lý:** Xuất phát từ `start`, DFS đi sâu hết mức có thể dọc theo một nhánh cho tới khi gặp ngõ cụt hoặc đích, sau đó mới quay lui (*backtrack*) sang nhánh khác.
* **Cấu trúc dữ liệu:** Sử dụng **Ngăn xếp LIFO** (`list` với `append` và `pop`). Trong mã nguồn [solver.py](./solver.py), danh sách hàng xóm được đảo ngược (`reversed(neighs)`) trước khi đẩy vào stack để thứ tự lấy ra khớp với thứ tự hướng trực quan (lên, xuống, trái, phải).
* **Tính chất:** Không đảm bảo tìm được đường đi ngắn nhất nếu mê cung có nhiều đường nối (có chu trình); thường phải duyệt nhiều ô ngõ cụt trước khi gặp đích.
* **Độ phức tạp:** Thời gian $O(|V| + |E|) = O(R \cdot C)$; Không gian $O(|V|)$.

### 3.4. Thuật toán Dijkstra
* **Nguyên lý:** Duy trì chi phí đường đi ngắn nhất tạm thời $g(n)$ từ `start` đến mỗi đỉnh $n$, luôn chọn mở rộng đỉnh chưa đóng (`closed`) có giá trị $g(n)$ nhỏ nhất.
* **Cấu trúc dữ liệu:** Sử dụng **Min-Heap** (`heapq`) lưu các cặp `(cost, cell)`, kết hợp `gscore` (`dict`) và `closed` (`set`).
* **Tính chất:** Luôn tìm được đường đi ngắn nhất. Trên lưới có trọng số cạnh đồng nhất bằng $1$, thứ tự mở rộng của Dijkstra tương đương với BFS, nhưng tốn thêm chi phí $O(\log |V|)$ cho mỗi thao tác heap.
* **Độ phức tạp:** Thời gian $O((|V| + |E|)\log |V|)$; Không gian $O(|V|)$.

### 3.5. Thuật toán A\* (A-Star)
* **Nguyên lý:** Cải tiến từ Dijkstra bằng cách bổ sung hàm đánh giá ước lượng khoảng cách còn lại tới đích (*heuristic*). Mỗi đỉnh $n$ được ưu tiên theo tổng chi phí:
  $$f(n) = g(n) + h(n)$$
  Trong đó:
  * $g(n)$: chi phí thực tế từ `start` đến $n$.
  * $h(n)$: khoảng cách **Manhattan** từ $n$ đến `goal`, được tính bởi hàm `Solver.manhattan`:
    $$h(n) = |r_n - r_{\text{goal}}| + |c_n - c_{\text{goal}}|$$
* **Tính chất:** Với di chuyển 4 hướng (không đi chéo) và chi phí mỗi bước là $1$, khoảng cách Manhattan là một heuristic **chấp nhận được (admissible)** vì không bao giờ đánh giá quá chi phí thực tế ($h(n) \le h^*(n)$). Nhờ vậy, A\* **vừa đảm bảo tìm được đường đi ngắn nhất**, vừa hướng thẳng về phía đích nên giảm đáng kể số lượng ô phải duyệt.
* **Độ phức tạp:** Thời gian trường hợp xấu nhất $O((|V| + |E|)\log |V|)$, nhưng trong thực tế nhanh hơn nhiều so với BFS và Dijkstra.

### 3.6. Bảng tổng hợp so sánh lý thuyết

| Thuật toán | Cấu trúc dữ liệu | Thông tin dẫn hướng | Tối ưu (Ngắn nhất) | Độ phức tạp thời gian |
| :--- | :--- | :---: | :---: | :--- |
| **BFS** | Queue (`deque`) | Không | Có | $O(V + E)$ |
| **DFS** | Stack (`list`) | Không | Không | $O(V + E)$ |
| **Dijkstra** | Min-Heap (`heapq`) | Không ($g(n)$) | Có | $O((V + E)\log V)$ |
| **A\*** | Min-Heap (`heapq`) | Có ($g(n) + h(n)$) | Có | $O((V + E)\log V)$ |

---

## CHƯƠNG 4. THIẾT KẾ HỆ THỐNG VÀ CÀI ĐẶT

### 4.1. Kiến trúc hệ thống
Hệ thống được tổ chức theo mô hình tách biệt rõ ràng giữa **Dữ liệu (`Maze`)**, **Giải thuật (`Solver`)** và **Hiển thị (`GUI`)**:

```mermaid
flowchart LR
    M["maze.py (Maze)\nSinh lưới, tường, Start/Goal"] --> G["main.py (GUI)\nPygame, hiệu ứng, thống kê"]
    G --> S["solver.py (Solver)\nBFS, DFS, Dijkstra, A*"]
    S -->|"Generator (yield từng bước) / Batch"| G
```

### 4.2. Chi tiết các module
1. **[maze.py](./maze.py) (`class Maze`):**
   * Khởi tạo lưới mặc định `rows=25, cols=35` và tự động gọi `generate_prim()`.
   * Cung cấp các phương thức `is_in_bounds`, `is_valid_cell`, `set_start`, `set_goal`, `toggle_wall`, `generate_empty`, `generate_random`, `generate_prim`.
2. **[solver.py](./solver.py) (`class Solver`):**
   * Cung cấp hàm hợp nhất `solve(start, goal, mode, as_generator)`:
     * Khi `as_generator=True`: Trả về generator (`solve_bfs_generator`, `solve_dfs_generator`, `solve_dijkstra_generator`, `solve_astar_generator`), mỗi bước `yield` ra ô đang xét và trả về dictionary thống kê (`visited_order`, `parent`, `path`, `visited_count`, `time_ms`) khi kết thúc (`StopIteration.value`).
     * Khi `as_generator=False`: Chạy batch (`run_bfs`, `run_dfs`, `run_dijkstra`, `run_astar`) trả về `(visited_order, parent, path)`.
3. **[main.py](./main.py) (`class GUI`):**
   * Vẽ lưới 60 FPS với `pygame.time.Clock()`, hỗ trợ co giãn cửa sổ (`VIDEORESIZE`) và tự động cập nhật `CELL_SIZE`.
   * Cài đặt các hàm hiệu ứng hình ảnh (`ease_out`, `blend`, `apply_brightness`, `random_wave`, `update_path_reveal`) và hiển thị icon emoji (`🤖`, `🎯`, `🔵`, `⭐`, `🧱`, `🌳`, `🏠`, `🚧`, `🏢`).

### 4.3. Bảng điều khiển tương tác trong ứng dụng

| Phím / Thao tác | Chức năng |
| :--- | :--- |
| **Chuột trái** | Đặt hoặc xóa tường tại ô được chọn |
| **`S` + Chuột trái** | Đặt điểm xuất phát (`Start`) |
| **`G` + Chuột trái** | Đặt điểm đích (`Goal`) |
| **`1` / `2` / `3` / `4`** | Chọn thuật toán: `BFS` / `DFS` / `Dijkstra` / `A*` |
| **`Space`** | Bắt đầu chạy thuật toán tìm đường |
| **`B`** | Chuyển đổi qua lại giữa chế độ `GENERATOR` (hoạt ảnh) và `BATCH` (tức thì) |
| **`W`** | Bật / Tắt hiển thị icon vật thể trên tường |
| **`R`** | Tạo mê cung mới và đặt lại toàn bộ trạng thái |

---

## CHƯƠNG 5. KẾT QUẢ THỰC NGHIỆM VÀ PHÂN TÍCH

### 5.1. Kịch bản kiểm thử
Để đánh giá khách quan hiệu năng thuần túy của 4 thuật toán (không tính độ trễ vẽ khung hình của giao diện), tiến hành chạy `Solver.solve(..., as_generator=False)` trên cùng một bản đồ `Maze(25, 35)` sinh bởi `generate_prim()` với `random.seed(42)`:
* **Tổng số ô:** $25 \times 35 = 875$ ô (gồm `540` ô đường đi và `335` ô tường).
* **Điểm đầu – cuối:** `Start = (0, 0)`, `Goal = (24, 34)`.

### 5.2. Kết quả đo đạc

| Thuật toán | Số ô đã duyệt (`visited_count`) | Tỉ lệ ô trống phải duyệt | Độ dài đường đi (`path_len`) | Thời gian thực thi |
| :--- | :---: | :---: | :---: | :---: |
| **BFS** | `477` | `88.3%` | `69` | `0.400 ms` |
| **DFS** | `525` | `97.2%` | `69` | `0.493 ms` |
| **DIJKSTRA** | `477` | `88.3%` | `69` | `0.521 ms` |
| **ASTAR (A\*)** | **`150`** | **`27.8%`** | `69` | **`0.190 ms`** |

### 5.3. Phân tích kết quả
1. **Tính tối ưu về độ dài đường đi:** Cả **BFS**, **Dijkstra** và **A\*** đều tìm ra đường đi ngắn nhất có độ dài **`69` ô**. Trong mê cung sinh bởi thuật toán Prim (cấu trúc gần như cây, ít chu trình), **DFS** cũng cho ra độ dài `69` vì gần như chỉ có duy nhất một đường nối giữa `Start` và `Goal`; tuy nhiên khi bản đồ có nhiều khoảng trống hoặc nhiều đường rẽ, DFS sẽ không còn giữ được tính tối ưu này.
2. **Sự tương đồng giữa BFS và Dijkstra trên lưới không trọng số:** Cả hai đều duyệt đúng **`477` ô**. Lý do là mọi cạnh đều có chi phí bằng `1`, nên hàng đợi ưu tiên của Dijkstra mở rộng các ô theo đúng thứ tự khoảng cách tăng dần giống hệt hàng đợi FIFO của BFS. Tuy nhiên, BFS chạy nhanh hơn (`0.400 ms` so với `0.521 ms`) do thao tác trên `deque` có độ phức tạp $O(1)$ thay vì $O(\log V)$ trên `heapq`.
3. **Hạn chế của DFS:** DFS duyệt tới **`525` ô** (`97.2%` số ô trống của mê cung) trước khi chạm đích, do đặc thù đi sâu vào các nhánh cụt không liên quan đến hướng của `Goal`.
4. **Hiệu quả vượt trội của A\*:** Nhờ hàm heuristic Manhattan định hướng trực tiếp về `(24, 34)`, A\* chỉ cần mở rộng **`150` ô** — giảm **`68.6%`** số ô duyệt so với BFS/Dijkstra và giảm **`71.4%`** so với DFS, đồng thời đạt thời gian thực thi nhanh nhất (**`0.190 ms`**) mà vẫn đảm bảo đường đi ngắn nhất.

---

## CHƯƠNG 6. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

### 6.1. Kết luận
Mini Project đã hoàn thành đầy đủ các mục tiêu đề ra: xây dựng thành công ứng dụng trực quan hóa tìm đường trong mê cung với 4 thuật toán kinh điển (**BFS, DFS, Dijkstra, A\***), kết hợp sinh mê cung tự động bằng **Prim** và giao diện tương tác thời gian thực bằng **Pygame**. Kết quả thực nghiệm trên mã nguồn cho thấy sự phù hợp hoàn toàn với lý thuyết CTDL&GT: **A\*** là thuật toán cân bằng tốt nhất giữa tốc độ, số lượng ô phải khảo sát và tính tối ưu đường đi trên lưới 2D.

### 6.2. Hướng phát triển
* **Hỗ trợ bản đồ có trọng số:** Cho phép đặt các loại địa hình có chi phí đi qua khác nhau (ví dụ: đường nhựa = `1`, bãi lầy = `5`) để làm nổi bật sự khác biệt giữa BFS (không xét trọng số) và Dijkstra/A\*.
* **Mở rộng di chuyển 8 hướng:** Cho phép đi chéo với chi phí $\sqrt{2}$ và bổ sung hàm heuristic Euclidean hoặc Octile.
* **Lưu và nạp bản đồ:** Hỗ trợ xuất/nhập ma trận mê cung ra file JSON hoặc CSV để tái sử dụng các kịch bản kiểm thử cố định.
