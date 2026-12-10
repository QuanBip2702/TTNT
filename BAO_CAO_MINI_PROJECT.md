# BÁO CÁO MINI PROJECT — MÔN TRÍ TUỆ NHÂN TẠO (CSE3050)

**Trường Đại học Việt Nhật – Đại học Quốc gia Hà Nội**  
**Học phần:** Trí tuệ nhân tạo (`CSE3050`) — Giảng viên: TS. Bùi Huy Kiên  
**Tên chủ đề:** *Mô phỏng và so sánh tìm kiếm mù (BFS, DFS) với tìm kiếm có thông tin (Greedy Best-First Search) trên bản đồ đa địa hình, 8 hướng và đa điểm trung gian*  
**Nhóm thực hiện:** Nhóm `...` *(Điền họ tên & MSSV các thành viên tại Phụ lục A)*  
**Mã nguồn & Hướng dẫn:** [main.py](./main.py), [maze.py](./maze.py), [solver.py](./solver.py), [README.md](./README.md)

---

## CHƯƠNG 1. TỔNG QUAN ĐỀ TÀI & PHÁT BIỂU BÀI TOÁN

### 1.1. Tên chủ đề, Nội dung thực hiện và Ý nghĩa
* **Tên chủ đề:** Mô phỏng và đánh giá thực nghiệm các thuật toán tìm kiếm trên không gian trạng thái (**BFS**, **DFS** và **Greedy Best-First Search**) cho bài toán điều hướng đa địa hình, 8 hướng và đa điểm trung gian.
* **Nội dung thực hiện:**
  1. Mô hình hóa tác tử điều hướng theo khung **PEAS** và phát biểu bài toán tìm kiếm trạng thái đơn gồm 4 thành phần (theo bài giảng Chương 2 & Chương 3).
  2. Xây dựng môi trường lưới 2D có **trọng số địa hình** (đường bằng, cỏ, bùn/kẹt xe, tường) và bộ sinh dữ liệu bản đồ tự động (`generate_prim`, `generate_weighted_terrain`, `generate_empty`, `generate_random`).
  3. Cài đặt **3 thuật toán** trọng tâm (`BFS`, `DFS`, `Greedy Best-First Search`) hỗ trợ cả **4 hướng / 8 hướng** (không cắt góc) và **đi qua nhiều điểm trung gian (Checkpoints)**.
  4. Xây dựng giao diện trực quan bằng Pygame hiển thị hoạt ảnh từng bước, bảng so sánh chỉ số (`visited`, `path_len`, `cost`, `time_ms`) và bộ kiểm thử tự động `pytest`.
* **Ý nghĩa:**
  * **Học thuật:** Trực quan hóa sự khác biệt giữa **tìm kiếm mù** (*BFS, DFS*) và **tìm kiếm heuristic** (*Greedy Best-First Search*) về số nút phải duyệt, tốc độ tìm đích và tính tối ưu đường đi.
  * **Thực tiễn:** Mô phỏng bài toán điều hướng cho robot hoặc tác nhân di chuyển trên địa hình thực tế có chướng ngại vật, bề mặt cản khác nhau và nhiều điểm dừng bắt buộc.

### 1.2. Mô tả Tác tử & Môi trường theo PEAS (Chương 2)

| Thành phần PEAS | Mô tả trong hệ thống |
| :--- | :--- |
| **P** (*Performance* – Độ đo hiệu năng) | Số ô phải duyệt (`visited_count`), thời gian tìm kiếm (`time_ms`), số bước đi (`path_len`) và tổng chi phí địa hình (`path_cost`). |
| **E** (*Environment* – Môi trường) | Lưới bản đồ 2D kích thước $25 \times 35$ gồm đường bằng (`x1`), cỏ (`x3`), bùn/kẹt xe (`x6`), tường cản và các điểm trung gian (`Checkpoints`). |
| **A** (*Actuators* – Bộ phận hoạt động) | Lệnh di chuyển sang 4 ô kề hoặc 8 ô lân cận (lên, xuống, trái, phải và 4 hướng chéo hợp lệ). |
| **S** (*Sensors* – Bộ phận cảm biến) | Quan sát tọa độ hiện tại của tác tử, bản đồ địa hình, vị trí vật cản, các `Checkpoints` và điểm đích `Goal`. |

* **Phân loại môi trường (theo `L2-Tac-tu.pdf`):** Quan sát hoàn toàn (*Fully observable*), Xác định (*Deterministic*), Tuần tự (*Sequential*), Tĩnh trong lúc lập kế hoạch (*Static*), Rời rạc (*Discrete*) và Đơn tác tử (*Single agent*).

### 1.3. Phát biểu bài toán trạng thái đơn (4 thành phần – Chương 3)
1. **Trạng thái đầu ($s_0$):** Tọa độ `Start` $= (r_s, c_s)$ trên lưới (kèm danh sách điểm trung gian `Checkpoints` $= [p_1, \dots, p_k]$).
2. **Tập hành động & Hàm chuyển trạng thái $S(x)$:** Tại ô $x = (r, c)$, tác nhân di chuyển sang ô lân cận $y = (r + \Delta r, c + \Delta c)$ hợp lệ trong biên và không phải tường (`grid[y] != 1`). Với bước chéo ($\Delta r \neq 0, \Delta c \neq 0$), yêu cầu hai ô kề vuông góc $(r + \Delta r, c)$ và $(r, c + \Delta c)$ đều không phải tường (ngăn cắt góc).
3. **Kiểm tra mục tiêu (*Goal test*):** Đạt trạng thái $x = \text{Goal}$ (khi có `Checkpoints`, giải thuật giải tuần tự từng chặng $s_0 \to p_1 \to \dots \to p_k \to \text{Goal}$).
4. **Chi phí đường đi $c(x, a, y)$:**
   $$c(x, a, y) = \text{step\_mult}(x, y) \times w(y), \quad \text{với } \text{step\_mult} = \begin{cases} 1.0 & \text{đi thẳng} \\ \sqrt{2} & \text{đi chéo} \end{cases}$$
   trong đó $w(y) \in \{1, 3, 6\}$ là trọng số địa hình tại ô đích $y$.

---

## CHƯƠNG 2. DỮ LIỆU & PHƯƠNG PHÁP THU THẬP / SINH DỮ LIỆU

### 2.1. Mô tả dữ liệu sử dụng
Đề tài không sử dụng tập dữ liệu tĩnh từ tệp ngoài, mà sử dụng **dữ liệu lưới 2D có trọng số** biểu diễn trực tiếp trong bộ nhớ (kích thước mặc định $25 \times 35 = 875$ ô):

| Mã ô | Loại địa hình | Trọng số $w(y)$ | Ý nghĩa thực tế |
| :---: | :--- | :---: | :--- |
| `0` | Đường bằng (`TERRAIN_FREE`) | `1` | Mặt sàn sạch / đường thông thoáng |
| `1` | Tường (`TERRAIN_WALL`) | $\infty$ | Vật cản không thể đi qua |
| `2` | Cỏ / gồ ghề (`TERRAIN_ROUGH`) | `3` | Thảm mỏng / đường đông xe |
| `3` | Bùn / kẹt xe (`TERRAIN_MUD`) | `6` | Thảm dày / đường ùn tắc nặng |

### 2.2. Nguồn và Phương pháp sinh / thu thập dữ liệu
* **Sinh tự động (Procedural Generation trong [maze.py](./maze.py)):**
  * `generate_prim()`: Thuật toán Prim ngẫu nhiên tạo mê cung cây khung liên thông gồm `0` và `1`.
  * `generate_weighted_terrain()`: Sinh bản đồ kịch bản thực tế có vùng cỏ (`x3`), vùng bùn (`x6`) và các khối tường tạo hành lang.
  * `generate_empty()` / `generate_random(density=0.28)`: Lưới trống hoặc phân bố tường ngẫu nhiên.
* **Thu thập dữ liệu tương tác (Interactive Input):** Người dùng click chuột trực tiếp để đặt `Start`, `Goal`, `Checkpoints` và vẽ thêm tường, cỏ, bùn bằng cọ vẽ.
* **Đặc tả Đầu vào / Đầu ra (Input / Output):**
  * *Input:* Ma trận `grid` ($R \times C$), `Start`, `Goal`, danh sách `Checkpoints`, chế độ `4/8 hướng` và thuật toán lựa chọn (`bfs`, `dfs`, `greedy`).
  * *Output:* Thứ tự các ô đã duyệt (`visited_order`), cây truy vết (`parent`), đường đi kết quả (`path`), tổng chi phí (`total_cost`) và thời gian thực thi CPU (`time_ms`).

---

## CHƯƠNG 3. CƠ SỞ LÝ THUYẾT CÁC THUẬT TOÁN ĐÃ SỬ DỤNG

### 3.1. Nhóm Tìm kiếm không có thông tin (Chương 3 – `L3-Tim-kiem-co-ban.pdf`)
* **BFS (*Breadth-First Search*):** Sử dụng hàng đợi FIFO (`collections.deque`), phát triển các nút chưa xét theo từng lớp độ sâu $d$. Trên đồ thị không trọng số (hoặc trọng số bằng nhau), BFS đảm bảo tìm ra đường **ít bước nhảy nhất** (*hop-count optimal*), nhưng phải duyệt loang rộng ra xung quanh nên tốn nhiều nút.
* **DFS (*Depth-First Search*):** Sử dụng ngăn xếp LIFO (`list`), đi sâu hết một nhánh trước khi quay lui. Cài đặt theo hướng *Graph Search* (dùng mảng đánh dấu `closed` tránh lặp vô hạn trên lưới có chu trình). DFS dùng ít bộ nhớ biên nhưng **không tối ưu** về độ dài đường đi.

### 3.2. Nhóm Tìm kiếm có thông tin / Heuristic (Chương 4)
* **Greedy Best-First Search (*GBFS*):** Sử dụng hàng đợi ưu tiên Min-Heap (`heapq`) sắp xếp nút theo hàm đánh giá $f(n) = h(n)$ — chỉ dựa vào ước lượng khoảng cách từ nút hiện tại $n$ đến `Goal`, ưu tiên mở rộng nút có vẻ gần đích nhất trước:
  * **Chế độ 4 hướng — Khoảng cách Manhattan:** $h_{\text{M}}(n) = |r_n - r_g| + |c_n - c_g|$.
  * **Chế độ 8 hướng — Khoảng cách Octile:** $h_{\text{O}}(n) = \max(\Delta r, \Delta c) + (\sqrt{2} - 1)\min(\Delta r, \Delta c)$.
* **Đặc điểm:** Nhờ có thông tin heuristic dẫn hướng, Greedy bỏ qua các nhánh đi ngược hướng đích nên số nút mở rộng và thời gian chạy giảm mạnh so với BFS/DFS. Tuy nhiên, vì không cộng chi phí đã đi $g(n)$ và không xét trọng số địa hình, Greedy **không đảm bảo tìm ra đường có tổng chi phí nhỏ nhất** nếu bị bẫy tường hoặc đi qua vùng bùn.

### 3.3. Bảng tổng hợp lý thuyết (với hệ số phân nhánh $b \le 4$ hoặc $8$)

| Thuật toán | Cấu trúc biên (*Fringe*) | Hoàn chỉnh? | Tối ưu? | Thời gian | Không gian |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **BFS** | Queue FIFO (`deque`) | Có | Chỉ khi trọng số bằng nhau | $O(b^{d+1})$ | $O(b^{d+1})$ |
| **DFS** *(Graph search)* | Stack LIFO (`list`) | Có (lưới hữu hạn) | Không | $O(b^m)$ | $O(b \cdot m)$ |
| **Greedy (GBFS)** | Min-Heap theo $h(n)$ | Có (có `closed`/`seen`) | Không | $O(b^m)$ | $O(b^m)$ |

---

## CHƯƠNG 4. KẾT QUẢ CÀI ĐẶT & PHÂN TÍCH MÃ NGUỒN

### 4.1. Kiến trúc hệ thống
Dự án được tổ chức thành 3 module độc lập, tách biệt dữ liệu – giải thuật – giao diện:

```mermaid
flowchart LR
    M["maze.py (Maze)\nLưới trọng số, tường, Checkpoints"] --> G["main.py (GUI)\nPygame, cọ vẽ, Panel 3 thuật toán"]
    G --> S["solver.py (Solver)\nBFS, DFS, Greedy (GBFS)"]
    S -->|"Batch / Generator + Total Cost"| G
```

### 4.2. Các kỹ thuật cài đặt trọng tâm (phục vụ hỏi đáp code)
1. **Lưới 1 chiều đệm viền sentinel (`_run_core` trong [solver.py](./solver.py)):** Ma trận $R \times C$ được trải phẳng thành mảng `bytearray` kích thước $(R+2)\times(C+2)$ có viền tường `1` bao quanh. Nhờ đó vòng lặp duyệt 4 hoặc 8 hàng xóm không cần kiểm tra biên, đồng thời `closed` và `seen` là `bytearray` truy xuất $O(1)$.
2. **Ngăn cắt góc khi đi chéo (`allow_diagonal=True`):** Khi chuyển động chéo $(\Delta r, \Delta c)$ với $\Delta r, \Delta c \in \{-1, 1\}$, thuật toán kiểm tra đồng thời `flat[cur + a] != 1 and flat[cur + b] != 1` (hai ô cạnh kề) để không đi xuyên kẽ hai ô tường chéo nhau.
3. **Đa điểm trung gian (`_run_waypoints`):** Nối tuần tự từng chặng $[s_0, p_1, \dots, p_k, \text{Goal}]$, gộp `visited_order` theo thứ tự xuất hiện đầu tiên không trùng lặp và trả về đường đi rỗng nếu có chặng bị chặn.
4. **Hợp nhất Generator & Batch:** `_run_core` chạy 1 lần đo thời gian CPU thuần (`time.perf_counter()`, không tính độ trễ khung hình 60 FPS), sau đó `_as_gen` dùng `yield from visited_order` để vẽ hoạt ảnh.
5. **Tối ưu giao diện Pygame ([main.py](./main.py)):** Cache bề mặt bản đồ tĩnh (`_static_maze_surf`), cache emoji, cache bảng thống kê (`_panel_surf`) và nướng các ô hết animation vào `_overlay_surf`.
6. **Kiểm thử tự động ([test_maze_solver_gui.py](./tests/test_maze_solver_gui.py)):** Gồm **80 test case** `pytest` kiểm tra bất biến cây khung Prim, tính hoàn chỉnh, chặn cắt góc, đa điểm trung gian, hành vi Greedy (kể cả bẫy ngõ cụt) và thao tác GUI.

### 4.3. Bảng điều khiển tương tác trong ứng dụng
* **`1` – `3`:** Chọn thuật toán (`1: BFS`, `2: DFS`, `3: Greedy (GBFS)`).
* **`Space`:** Chạy thuật toán | **`8`:** Bật/tắt đi chéo 8 hướng | **`B`:** Đổi `Generator` / `Batch` | **`C`:** Đổi màu đường Batch.
* **`S` / `G` / `P` + Click:** Đặt `Start`, `Goal`, `Checkpoint` | **`X`:** Xóa hết `Checkpoint`.
* **Click chuột trái:** Vẽ theo cọ | **`T`:** Đổi cọ (`Tường` / `Cỏ x3` / `Bùn x6` / `Đường x1`) | **`M`:** Đổi bản đồ (`PRIM` / `WEIGHTED` / `EMPTY`) | **`R`:** Tạo mới.

---

## CHƯƠNG 5. KẾT QUẢ THỰC NGHIỆM & PHÂN TÍCH SO SÁNH

### 5.1. Số liệu đo đạc trên bản đồ địa hình ($25 \times 35$) và mê cung Prim
* **Kịch bản A (Địa hình, không Checkpoint):** `Start = (12, 2)` $\to$ `Goal = (12, 32)`
* **Kịch bản B (Địa hình, có 1 Checkpoint — demo khởi động):** `(12, 2)` $\to$ `CP(6, 16)` $\to$ `(12, 32)`
* **Kịch bản C (Mê cung Prim chuẩn, `seed=42`):** `(0, 0)` $\to$ `(24, 33)` (`537` ô trống)

| Kịch bản | Chế độ | Thuật toán | Ô đã duyệt (`visited`) | Số bước (`path_len`) | Tổng chi phí (`cost`) | Thời gian (Batch) |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: |
| **A (Địa hình)** | 4 hướng | `BFS` | `653` | **`31`** | `102.00` | `0.223 ms` |
| **A (Địa hình)** | 4 hướng | `DFS` | `761` | `687` | `1314.00` | `0.342 ms` |
| **A (Địa hình)** | 4 hướng | `GREEDY` | **`31`** | **`31`** | `102.00` | **`0.078 ms`** |
| **A (Địa hình)** | 8 hướng | `BFS` | `783` | **`31`** | `102.00` | `0.530 ms` |
| **A (Địa hình)** | 8 hướng | `DFS` | `761` | `687` | `1314.00` | `0.732 ms` |
| **A (Địa hình)** | 8 hướng | `GREEDY` | **`31`** | **`31`** | `102.00` | **`0.050 ms`** |
| **B (Có CP `(6,16)`)** | 4 hướng | `BFS` | `740` | **`43`** | `120.00` | `0.473 ms` |
| **B (Có CP `(6,16)`)** | 4 hướng | `DFS` | `782` | `733` | `1456.00` | `0.694 ms` |
| **B (Có CP `(6,16)`)** | 4 hướng | `GREEDY` | **`43`** | **`43`** | **`82.00`** | **`0.061 ms`** |
| **B (Có CP `(6,16)`)** | 8 hướng | `BFS` | `788` | **`33`** | **`93.84`** | `0.868 ms` |
| **B (Có CP `(6,16)`)** | 8 hướng | `GREEDY` | **`33`** | **`33`** | `104.08` | **`0.071 ms`** |
| **C (Prim `seed=42`)** | 4 hướng | `BFS` | `496` | `66` | `65.00` | `0.172 ms` |
| **C (Prim `seed=42`)** | 4 hướng | `DFS` | `409` | `66` | `65.00` | `0.183 ms` |
| **C (Prim `seed=42`)** | 4 hướng | `GREEDY` | **`142`** | `66` | `65.00` | **`0.089 ms`** |

### 5.2. Phân tích kết quả thực nghiệm
1. **Tác dụng dẫn hướng của Heuristic trong `Greedy`:** Ở kịch bản A và B (4 hướng), `Greedy` chỉ cần mở rộng đúng `31` và `43` ô (bằng đúng độ dài đường đi, gần như không đi lạc) trong `0.06–0.08 ms` — **giảm 94%–95% số ô phải duyệt** và **nhanh hơn ~3x–7.7x** so với `BFS` (`653` và `740` ô). Trên mê cung Prim (kịch bản C), `Greedy` cũng giảm **71.4%** số ô duyệt (`142` so với `496` của `BFS`).
2. **Nhược điểm của Tìm kiếm mù (`BFS`, `DFS`):** `BFS` phải loang gần hết bản đồ trống mới tới đích; `DFS` trên bản đồ có nhiều khoảng trống đi lòng vòng tới `687–733` bước (`cost = 1314–1456`), kém xa `BFS` và `Greedy`.
3. **Giới hạn khi không có $g(n)$:** Vì cả `BFS` lẫn `Greedy` không tích lũy trọng số đường đi $g(n)$, ở kịch bản B 8 hướng dù đi chéo ngắn hơn (`33` bước), `Greedy` lại chọn nhánh đi qua vùng bùn (`cost = 104.08` so với `93.84` của `BFS`) — minh họa rõ ràng lý do lý thuyết khẳng định **Greedy không tối ưu về chi phí**.

---

## CHƯƠNG 6. LIÊN HỆ AI HIỆN ĐẠI, ĐẠO ĐỨC AI & KẾT LUẬN

### 6.1. Liên hệ công nghệ AI hiện đại
Các chiến lược tìm kiếm nền tảng (`BFS`, `DFS`, `Greedy Best-First Search`) là bước khởi đầu của lập kế hoạch hành động (*Automated Planning*) trong **điều hướng robot**, **NPC trong game** và **tìm đường bản đồ**. Trong AI hiện đại, hàm heuristic thủ công có thể kết hợp với mạng học sâu (*Learned Heuristic*) để định hướng nhanh trong không gian trạng thái khổng lồ.

### 6.2. Các vấn đề đạo đức & an toàn AI liên quan
* **An toàn khi ước lượng sai (*Heuristic Trap*):** Nếu dùng chiến lược tham lam hoàn toàn theo heuristic mà thiếu kiểm soát rủi ro/chi phí thực, tác nhân có thể lao vào vùng nguy hiểm hoặc đi vào ngõ cụt tốn năng lượng.
* **Tính minh bạch (*Explainability*):** Các thuật toán tìm kiếm cổ điển giải thích được rõ ràng lý do chọn từng ô qua cây `parent` và hàm khoảng cách $h(n)$.

### 6.3. Kết luận & Hướng phát triển
Mini Project đã hoàn thành đầy đủ yêu cầu của học phần `CSE3050` với 3 thuật toán **BFS, DFS, Greedy (GBFS)** trên bài toán đa địa hình, 8 hướng và đa điểm trung gian, đạt `80/80` kiểm thử tự động. Hướng mở rộng tiếp theo là bổ sung các thuật toán xét chi phí tích lũy $g(n)$ như **UCS** và **A\*** để tìm đường có tổng chi phí địa hình nhỏ nhất tuyệt đối.

---

## PHỤ LỤC A. MỨC ĐỘ ĐÓNG GÓP CỦA CÁC THÀNH VIÊN

| STT | Họ và tên | MSSV | Nhiệm vụ đảm nhận | Mức độ đóng góp |
| :---: | :--- | :--- | :--- | :---: |
| 1 | **Thành** | `...` | Mô hình hóa PEAS, dữ liệu lưới trọng số (`Maze`) và thuật toán **BFS** | **34%** |
| 2 | **Quân** | `...` | Giao diện Pygame (`GUI`), tối ưu hiển thị, chạy Demo và thuật toán **DFS** | **33%** |
| 3 | **Minh** | `...` | Thuật toán **Greedy (GBFS)** + Heuristic Manhattan/Octile, bộ test `pytest`, thực nghiệm & tổng hợp báo cáo | **33%** |

## TÀI LIỆU THAM KHẢO
1. Slide bài giảng học phần Trí tuệ nhân tạo (`L1-Gioi-thieu.pdf`, `L2-Tac-tu.pdf`, `L3-Tim-kiem-co-ban.pdf`) và Đề cương chi tiết `CSE3050`, Trường Đại học Việt Nhật – ĐHQGHN.
2. S. Russell, P. Norvig. *Artificial Intelligence: A Modern Approach* (3rd / 4th Edition). Pearson.
3. Đinh Mạnh Tường. *Trí tuệ nhân tạo – Cách tiếp cận hiện đại*. NXB Khoa học và Kỹ thuật, 2024.
