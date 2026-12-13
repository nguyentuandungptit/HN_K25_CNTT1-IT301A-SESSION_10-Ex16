# Phân tích và thiết kế: giải nén chuỗi lệnh robot

## 1. Input / Output

| Hàm | Đầu vào (kiểu dữ liệu) | Trả về khi hợp lệ | Trả về trong các bẫy |
|---|---|---|---|
| `decode_v1(commands)` | `commands` (`str`): chuỗi lệnh nén chỉ gồm `L`, `R`, `U`, `D`, chữ số `0`–`9`, `[` và `]` | Chuỗi (`str`) đầy đủ sau khi giải nén (VD: `"3[R]U"` -> `"RRRU"`, `"2[L3[R]]D"` -> `"LRRRLRRRD"`). | - **Bẫy 1 (số nhiều chữ số, ngoặc rỗng, chuỗi rỗng)**: `"10[U]"` -> `"UUUUUUUUUU"`, `"R2[]L"` -> `"RL"`, `""` -> `""`.<br>- **Bẫy 2 (ngoặc sai)**: `"3[R"`, `"2]R"`, `"R]["` -> `ValueError("Chuỗi lệnh không hợp lệ")`.<br>- **Bẫy 3 (số sai chỗ)**: `"[R]"`, `"0[R]"`, `"3R"`, `"2[R]3"` -> `ValueError("Chuỗi lệnh không hợp lệ")`.<br>- **Bẫy 4 (ký tự lạ)**: `"2[x]"` (hoặc đầu vào không phải `str`) -> `ValueError("Chuỗi lệnh không hợp lệ")`.<br>- **Bẫy 5 (lồng sâu 3.000 tầng)**: bị `RecursionError` khi sâu quá 997 tầng (do giới hạn call stack mặc định `1000`). |
| `decode_v2(commands)` | `commands` (`str`): chuỗi lệnh nén giống `decode_v1` | Chuỗi (`str`) đầy đủ sau khi giải nén, cho kết quả giống hệt `decode_v1` trên mọi chuỗi hợp lệ. | - **Bẫy 1–4**: xử lý giống hệt `decode_v1` (trả về `"UUUUUUUUUU"`, `"RL"`, `""` với Bẫy 1; báo `ValueError("Chuỗi lệnh không hợp lệ")` với Bẫy 2, 3, 4).<br>- **Bẫy 5 (lồng 3.000 tầng)**: giải nén thành công `"1["*3000 + "R" + "]"*3000` -> `"R"`, không gặp `RecursionError`. |
| `route_message(commands)` | `commands` (`str`): chuỗi lệnh nén nhận từ hệ thống điều khiển | Chuỗi thông báo (`str`) dùng `decode_v2`:<br>- Nếu dài `<= 12` bước: `"<số bước> bước: <chuỗi>"` (VD: `"9 bước: LRRRLRRRD"`).<br>- Nếu dài `> 12` bước: `"<số bước> bước: <12 bước đầu>..."` (VD: `"20 bước: RRRRRRRRRRRR..."`). | - **Bẫy 1**: `"10[U]"` -> `"10 bước: UUUUUUUUUU"`, `"R2[]L"` -> `"2 bước: RL"`, `""` -> `"0 bước: "`.<br>- **Bẫy 2–4**: bắt `ValueError` và trả về `"Từ chối: Chuỗi lệnh không hợp lệ"` (không dừng đột ngột).<br>- **Bẫy 5 (lồng 3.000 tầng)**: trả về `"1 bước: R"` trong ~1.35 ms (< 2 giây), không `RecursionError`. |

## 2. Giải pháp 1

**Ý tưởng (Đệ quy theo chỉ số - Recursive Descent):**
Duyệt chuỗi `commands` từ trái sang phải thông qua chỉ số `pos` trong một hàm đệ quy `_decode_recursive_block(commands, pos, inside_bracket)`. Khi gặp ký tự lệnh (`L`, `R`, `U`, `D`), hàm đưa thẳng vào danh sách đệm `parts` của tầng hiện tại; khi gặp chữ số tạo thành số nguyên dương `k` theo sau bởi `[`, hàm gọi đệ quy để giải nén toàn bộ khối bên trong cho tới dấu `]` tương ứng rồi nhân bản kết quả `k` lần. Cú pháp sai (ký tự lạ, `k == 0`, số không có `[`, thiếu `]` hoặc thừa `]`) lập tức ném `ValueError("Chuỗi lệnh không hợp lệ")`.

**Minh họa trên ví dụ ở mục 1:**
- `"3[R]U"`: tầng 0 đọc `k = 3`, gặp `[` -> gọi đệ quy tầng 1 đọc `'R'` rồi gặp `']'` trả về `"R"`, tầng 0 nhân 3 được `"RRR"`, đọc tiếp `'U'` -> `"RRRU"`.
- `"2[L3[R]]D"`: tầng 0 đọc `k = 2` -> tầng 1 đọc `'L'` và `k = 3` -> tầng 2 giải nén được `"R"`, trả về tầng 1 thành `"L" + "RRR" = "LRRR"`, trả về tầng 0 nhân 2 thành `"LRRRLRRR"`, nối `'D'` -> `"LRRRLRRRD"`.
- `"10[U]"`: tầng 0 ghép hai chữ số `'1'`, `'0'` thành `k = 10`, gọi đệ quy tầng 1 trả về `"U"`, nhân 10 -> `"UUUUUUUUUU"`.

**Mã giả:**

```text
HÀM decode_recursive(commands, pos, inside_bracket):
    parts <- danh sách rỗng
    TRONG KHI pos < độ dài(commands):
        ch <- commands[pos]
        NẾU ch thuộc {'L', 'R', 'U', 'D'}:
            thêm ch vào parts
            pos <- pos + 1
        NGƯỢC LẠI NẾU ch là chữ số '0'..'9':
            count <- 0
            TRONG KHI pos < độ dài(commands) VÀ commands[pos] là chữ số:
                count <- count * 10 + int(commands[pos])
                pos <- pos + 1
            NẾU count == 0 HOẶC pos >= độ dài(commands) HOẶC commands[pos] != '[':
                BÁO LỖI ValueError("Chuỗi lệnh không hợp lệ")
            sub_str, pos <- decode_recursive(commands, pos + 1, ĐÚNG)
            thêm (sub_str * count) vào parts
        NGƯỢC LẠI NẾU ch == ']':
            NẾU KHÔNG inside_bracket:
                BÁO LỖI ValueError("Chuỗi lệnh không hợp lệ")
            TRẢ VỀ nối(parts), pos + 1
        NGƯỢC LẠI:
            BÁO LỖI ValueError("Chuỗi lệnh không hợp lệ")
    NẾU inside_bracket:
        BÁO LỖI ValueError("Chuỗi lệnh không hợp lệ")
    TRẢ VỀ nối(parts), pos
```

## 3. Giải pháp 2

**Ý tưởng (Ngăn xếp tường minh với vòng lặp - Iterative Stack):**
Dùng một ngăn xếp `stack` lưu các cặp `(curr_parts, curr_num)` (bộ đệm của tầng cha và số lần lặp đang chờ) và duyệt từng ký tự trong một vòng lặp duy nhất. Khi gặp chữ số thì tích lũy vào `curr_num` (kèm cờ `has_num`); gặp `[` thì kiểm tra `has_num` và `curr_num > 0`, đẩy `(curr_parts, curr_num)` vào `stack` rồi mở bộ đệm mới; gặp `]` thì lấy tầng trên cùng ra, nối chuỗi giải nén của tầng con lặp `count` lần vào bộ đệm tầng cha. Kết thúc chuỗi, nếu vẫn còn số chưa mở ngoặc hoặc `stack` chưa rỗng thì báo `ValueError("Chuỗi lệnh không hợp lệ")`.

**Minh họa trên ví dụ ở mục 1:**
- `"3[R]U"`: đọc `'3'` (`curr_num=3`) -> `'['` đẩy `([], 3)` vào `stack` -> `'R'` (`curr_parts=['R']`) -> `']'` pop `([], 3)` nối `"RRR"` -> `'U'` thêm `'U'` -> `"RRRU"`.
- `"2[L3[R]]D"`: đẩy `([], 2)` -> thêm `'L'` -> đẩy `(['L'], 3)` -> thêm `'R'` -> gặp `']'` thứ nhất pop `(['L'], 3)` được `['L', 'RRR']` -> gặp `']'` thứ hai pop `([], 2)` được `['LRRRLRRR']` -> thêm `'D'` -> `"LRRRLRRRD"`.
- `"10[U]"`: đọc `'1'`, `'0'` (`curr_num=10`) -> `'['` đẩy `([], 10)` -> `'U'` -> `']'` pop và nhân 10 -> `"UUUUUUUUUU"`.

**Mã giả:**

```text
HÀM decode_stack(commands):
    stack <- danh sách rỗng
    curr_parts <- danh sách rỗng
    curr_num <- 0
    has_num <- SAI

    VỚI MỖI ch TRONG commands:
        NẾU ch là chữ số '0'..'9':
            curr_num <- curr_num * 10 + int(ch)
            has_num <- ĐÚNG
        NGƯỢC LẠI NẾU ch == '[':
            NẾU KHÔNG has_num HOẶC curr_num == 0:
                BÁO LỖI ValueError("Chuỗi lệnh không hợp lệ")
            đẩy (curr_parts, curr_num) vào stack
            curr_parts <- danh sách rỗng; curr_num <- 0; has_num <- SAI
        NGƯỢC LẠI NẾU ch == ']':
            NẾU has_num HOẶC stack rỗng:
                BÁO LỖI ValueError("Chuỗi lệnh không hợp lệ")
            prev_parts, count <- pop(stack)
            thêm (nối(curr_parts) * count) vào prev_parts
            curr_parts <- prev_parts
        NGƯỢC LẠI NẾU ch thuộc {'L', 'R', 'U', 'D'}:
            NẾU has_num:
                BÁO LỖI ValueError("Chuỗi lệnh không hợp lệ")
            thêm ch vào curr_parts
        NGƯỢC LẠI:
            BÁO LỖI ValueError("Chuỗi lệnh không hợp lệ")

    NẾU has_num HOẶC stack không rỗng:
        BÁO LỖI ValueError("Chuỗi lệnh không hợp lệ")
    TRẢ VỀ nối(curr_parts)
```

## 4. Đo thời gian và số thao tác

Đo bằng `timeit.timeit(..., number=50) / 50` (trung bình giây/lần gọi) và đếm tổng số thao tác cơ bản (`ops`: số lần đọc ký tự, `append` vào `parts`, `push`/`pop` ngăn xếp hoặc gọi đệ quy, và số phần tử được `join`).

| Kích thước | Giải pháp 1 (giây) | Giải pháp 2 (giây) | Số thao tác GP1 | Số thao tác GP2 |
|---|---|---|---|---|
| 1.000 tầng `1[...]` (`len = 3.001`) | `RecursionError` (vượt giới hạn 1.000) | `0.000434` | Lỗi ở tầng 998 | `7.003` |
| 2.000 tầng `1[...]` (`len = 6.001`) | `RecursionError` (vượt giới hạn 1.000) | `0.000874` | Lỗi ở tầng 998 | `14.003` |
| 4.000 tầng `1[...]` (`len = 12.001`) | `RecursionError` (vượt giới hạn 1.000) | `0.001840` | Lỗi ở tầng 998 | `28.003` |
| Chuỗi phẳng `100.000` ký tự `"R"` | `0.006308` | `0.009594` | `300.000` | `300.000` |

*Đo bổ sung `route_message("1[" * 3000 + "R" + "]" * 3000)`*: `0.001346` giây/lần gọi (`~1.35 ms`), trả về `"1 bước: R"`.

Phiên bản Python và máy đo: `Python 3.14.10`, `Linux-7.3.7-arch1-1-x86_64-with-glibc2.44`, CPU `AMD Ryzen 5 7520U with Radeon Graphics` (`sys.getrecursionlimit() == 1000`).

**Nhận xét số đo:**
- Trên chuỗi lồng sâu `1.000 -> 2.000 -> 4.000` tầng, Giải pháp 1 thất bại hoàn toàn do chạm giới hạn ngăn xếp lời gọi (`RecursionError`). Giải pháp 2 chạy mượt mà và thời gian tăng tuyến tính theo số tầng (`0.000434s -> 0.000874s [2.01x] -> 0.001840s [2.11x]`), số thao tác cũng tăng đúng `2x` (`7.003 -> 14.003 -> 28.003`), khớp độ phức tạp $O(N + M)$.
- Trên chuỗi phẳng `100.000` ký tự, cả hai đều đạt $O(N)$ (`300.000` thao tác); Giải pháp 1 nhanh hơn một chút (`6.31 ms` so với `9.59 ms`) vì không tốn chi phí kiểm tra trạng thái vòng `for` cho ngoặc ở cùng một hàm, nhưng chênh lệch rất nhỏ (~3 ms cho 100.000 lệnh).

## 5. So sánh

| Tiêu chí | Giải pháp 1 (Đệ quy) | Giải pháp 2 (Ngăn xếp) |
|---|---|---|
| Thời gian (Big-O) | $O(N + M)$ với $N$ là độ dài chuỗi nén, $M$ là độ dài chuỗi giải nén (nếu không quá giới hạn đệ quy) | $O(N + M)$ trên mọi độ sâu |
| Bộ nhớ phụ (Big-O) | $O(D + M)$ với $D$ là độ sâu ngoặc lồng; mỗi tầng chiếm 1 stack frame nặng trên call stack | $O(D + M)$; chỉ lưu tuple `(list, int)` gọn nhẹ trên heap |
| Kết quả đo | Nhanh trên chuỗi phẳng (`0.0063s` / 100k ký tự), nhưng **sập (`RecursionError`)** từ 998 tầng trở lên | Tuyến tính ổn định: `0.00043s` (1k tầng), `0.00087s` (2k tầng), `0.00184s` (4k tầng), `0.00959s` (100k phẳng) |
| Dễ đọc, dễ bảo trì | Ngắn gọn, phản ánh tự nhiên cấu trúc lồng nhau của ngữ pháp ngoặc | Rất dễ đọc theo kiểu máy trạng thái tuyến tính, dễ gắn thêm kiểm tra lỗi từng ký tự |
| Phù hợp với bối cảnh | **Không phù hợp**: robot sẽ chết giữa chừng với `RecursionError` khi gặp chuỗi 3.000 tầng từ phần mềm cũ | **Rất phù hợp**: không bao giờ gặp `RecursionError`, tốn ít bộ nhớ hơn call stack và chạy trong ~1.35 ms với 3.000 tầng |

**Giải pháp được chọn và lý do:**
Chọn **Giải pháp 2 (`decode_v2` — Ngăn xếp tường minh)** cho `route_message`.
Lý do dựa trên bảng so sánh:
1. **Đáp ứng yêu cầu sống còn về độ sâu lồng nhau (Bẫy 5):** Giải pháp 1 sập do `RecursionError` ngay ở tầng `998`, vi phạm yêu cầu vận hành ("không bao giờ dừng giữa chừng vì lỗi của chính bộ giải nén" khi gặp chuỗi 3.000 tầng). Giải pháp 2 giải nén 3.000 tầng trong `0.001346 s` (~1.35 ms, nhanh hơn ngưỡng 2 giây hơn 1.400 lần) và vẫn chạy tốt ở 4.000+ tầng.
2. **Tiết kiệm bộ nhớ trên robot hạn chế tài nguyên:** Mỗi frame đệ quy của Python tốn hàng trăm byte trên call stack, còn mỗi phần tử trong `stack` của Giải pháp 2 chỉ là một tuple 2 phần tử trên heap.
3. **Độ phức tạp tối ưu $O(N + M)$ và bắt lỗi cú pháp tức thì:** Phát hiện và từ chối ngay mọi chuỗi sai (Bẫy 2, 3, 4) trong một lượt duyệt duy nhất.

## 6. Chạy tay

Chạy tay trên chuỗi `"2[L3[R]]D"` (chỉ số `0..8`):

| Ký tự | Giải pháp 1 (`_decode_recursive_block`) | Giải pháp 2 (`stack`, `curr_parts`, `curr_num`, `has_num`) |
|---|---|---|
| `2` (0) | Tầng 0 (`pos=0, inside=False`): đọc `'2'` -> `count=2`, `pos=1` | `curr_num=2`, `has_num=True`, `curr_parts=[]`, `stack=[]` |
| `[` (1) | Tầng 0: thấy `'['` (`count=2`), gọi đệ quy tầng 1 `(pos=2, inside=True)` | Đẩy `([], 2)` -> `stack=[([], 2)]`, `curr_parts=[]`, `curr_num=0`, `has_num=False` |
| `L` (2) | Tầng 1 (`pos=2`): đọc `'L'` -> `parts_1=['L']`, `pos=3` | Thêm `'L'` -> `curr_parts=['L']`, `stack=[([], 2)]` |
| `3` (3) | Tầng 1 (`pos=3`): đọc `'3'` -> `count=3`, `pos=4` | `curr_num=3`, `has_num=True`, `curr_parts=['L']`, `stack=[([], 2)]` |
| `[` (4) | Tầng 1: thấy `'['` (`count=3`), gọi đệ quy tầng 2 `(pos=5, inside=True)` | Đẩy `(['L'], 3)` -> `stack=[([], 2), (['L'], 3)]`, `curr_parts=[]`, `curr_num=0`, `has_num=False` |
| `R` (5) | Tầng 2 (`pos=5`): đọc `'R'` -> `parts_2=['R']`, `pos=6` | Thêm `'R'` -> `curr_parts=['R']`, `stack=[([], 2), (['L'], 3)]` |
| `]` (6) | Tầng 2 (`pos=6`): trả về `("R", 7)`. Tầng 1 nối `"R"*3` -> `parts_1=['L', 'RRR']`, `pos=7` | Pop `(['L'], 3)`, nối `"R"*3="RRR"` -> `curr_parts=['L', 'RRR']`, `stack=[([], 2)]` |
| `]` (7) | Tầng 1 (`pos=7`): trả về `("LRRR", 8)`. Tầng 0 nối `"LRRR"*2` -> `parts_0=['LRRRLRRR']`, `pos=8` | Pop `([], 2)`, nối `"LRRR"*2="LRRRLRRR"` -> `curr_parts=['LRRRLRRR']`, `stack=[]` |
| `D` (8) | Tầng 0 (`pos=8`): đọc `'D'` -> `parts_0=['LRRRLRRR', 'D']`, `pos=9` | Thêm `'D'` -> `curr_parts=['LRRRLRRR', 'D']`, `stack=[]` |
| Hết chuỗi | Tầng 0 (`inside=False`): trả về `"".join(parts_0) = "LRRRLRRRD"` | `has_num=False`, `stack=[]` -> trả về `"".join(curr_parts) = "LRRRLRRRD"` |

Độ sâu lồng lớn nhất mỗi giải pháp chịu được:
- **Giải pháp 1 (`decode_v1` - Đệ quy):** **997 tầng** với giới hạn đệ quy mặc định của Python (`sys.getrecursionlimit() == 1000`, trừ 3 khung gọi đầu của chương trình/hàm bọc); từ tầng **998** trở lên sẽ báo `RecursionError`.
- **Giải pháp 2 (`decode_v2` - Ngăn xếp):** **Không bị giới hạn bởi recursion limit** (chỉ phụ thuộc dung lượng RAM/heap của hệ thống; đã kiểm chứng chạy ổn định với **3.000** và **4.000** tầng trong dưới 2 ms).
