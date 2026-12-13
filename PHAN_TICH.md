# Phân tích và thiết kế: giải nén chuỗi lệnh robot

## 1. Input / Output

| Hàm | Đầu vào (kiểu dữ liệu) | Trả về khi hợp lệ | Trả về trong các bẫy |
|---|---|---|---|
| `decode_v1(commands)` | `commands`: `str` chỉ gồm `L R U D`, chữ số, `[` `]` | `str` chuỗi lệnh đầy đủ, ví dụ `"2[L3[R]]D"` → `"LRRRLRRRD"` | **Bẫy 1:** `10[U]` → `"UUUUUUUUUU"`; `R2[]L` → `"RL"`; `""` → `""`. **Bẫy 2:** `3[R`, `2]R`, `R][` → `ValueError("Chuỗi lệnh không hợp lệ")`. **Bẫy 3:** `[R]`, `0[R]`, `3R`, `2[R]3` → `ValueError`. **Bẫy 4:** `2[x]` → `ValueError`. **Bẫy 5:** lồng ≥ ~1.000 tầng → `RecursionError` (hạn chế của giải pháp đệ quy) |
| `decode_v2(commands)` | như trên | như `decode_v1` | Cùng kết quả và cùng `ValueError` với `decode_v1` ở bẫy 1–4. **Bẫy 5:** lồng 3.000 tầng → `"R"`, không lỗi |
| `route_message(commands)` | `commands`: `str` | `str` dạng `"<n> bước: <tối đa 12 bước đầu>"`, thêm `...` nếu n > 12 | Chuỗi sai (bẫy 2, 3, 4) → `"Từ chối: Chuỗi lệnh không hợp lệ"`. Chuỗi rỗng → `"0 bước: "`. Bẫy 5 → `"1 bước: R"`. Không bao giờ ném ngoại lệ |

Quy ước cú pháp: số lặp là dãy chữ số có giá trị > 0 (`0`, `00` bị từ chối; `01` hợp lệ vì bằng 1), bắt buộc đứng ngay trước `[`; mọi `[` phải có số đứng trước; `]` phải khớp một `[`.

## 2. Giải pháp 1: đệ quy xuống dần (recursive descent)

Ý tưởng: mỗi cặp ngoặc `k[...]` là một lời gọi đệ quy con. Hàm `parse_sequence(pos, inside_brackets)` đọc từ vị trí `pos`, gặp chữ cái thì thêm vào kết quả, gặp số thì đọc đủ số rồi gọi đệ quy cho phần trong ngoặc, gặp `]` thì trả `(chuỗi, vị trí kế tiếp)`. Lỗi cú pháp được phát hiện ngay tại chỗ.

Minh họa: `3[R]U` → gọi `parse(0)`: đọc `3`, thấy `[`, gọi `parse(2)` trả `("R", 4)`; ghép `"R"*3 = "RRR"`; đọc `U` → `"RRRU"`. Với `2[L3[R]]D` có hai tầng gọi lồng nhau (xem mục 6).

Mã giả:
```
parse(pos, inside):
    pieces = []
    while pos < n:
        c = s[pos]
        nếu c là L/R/U/D: pieces.add(c); pos++
        nếu c là chữ số:
            k = đọc hết dãy số
            nếu k == 0 hoặc s[pos] != '[': lỗi
            (inner, pos) = parse(pos+1, true)
            pieces.add(inner * k)
        nếu c == ']': nếu !inside: lỗi; trả (join(pieces), pos+1)
        còn lại ('[' trơ trọi, ký tự lạ): lỗi
    nếu inside: lỗi          # thiếu ']'
    trả (join(pieces), pos)
```

## 3. Giải pháp 2: ngăn xếp tường minh (vòng lặp)

Ý tưởng: thay ngăn xếp lời gọi của Python bằng một `list` làm ngăn xếp trên heap. Gặp `[`, đẩy (số lặp, danh sách mảnh của tầng cha) vào ngăn xếp rồi bắt đầu danh sách mảnh mới. Gặp `]`, lấy phần tử trên cùng ra, lặp phần vừa dựng `k` lần rồi nối vào tầng cha. Chỉ có một vòng `for` duy nhất nên không có giới hạn độ sâu.

Minh họa: `3[R]U` → `3` ghi nhớ; `[` đẩy `(3, [])`; `R` vào mảnh mới `[R]`; `]` lấy `(3, [])` ra, cha thành `["RRR"]`; `U` → `["RRR","U"]` → `"RRRU"`.

Mã giả:
```
stack = []; pieces = []; k = 0; dang_doc_so = false
for c in s:
    nếu c là chữ số: k = k*10 + c; dang_doc_so = true
    nếu c == '[':
        nếu !dang_doc_so hoặc k == 0: lỗi
        stack.push((k, pieces)); pieces = []; k = 0; dang_doc_so = false
    còn lại:
        nếu dang_doc_so: lỗi              # số không có '['
        nếu c là L/R/U/D: pieces.add(c)
        nếu c == ']':
            nếu stack rỗng: lỗi
            (t, cha) = stack.pop(); cha.add(join(pieces) * t); pieces = cha
        còn lại: lỗi
nếu dang_doc_so hoặc stack không rỗng: lỗi
trả join(pieces)
```

## 4. Đo thời gian và số thao tác

Chuỗi tầng: `"1[" * n + "R" + "]" * n`; chuỗi phẳng: `"LRUD" * 25000`. Thời gian lấy `min` của 5 lần `timeit.repeat(number=1)`. Số thao tác = tổng số ký tự phải sao chép khi `"".join` và lặp chuỗi, đếm bằng biến đếm trong `bench.py` (bản sao có đếm của từng giải pháp). Khi đo v1 phải nâng `sys.setrecursionlimit` và chạy trong thread có ngăn xếp lớn, nếu không v1 báo lỗi ở 1.000 tầng trở lên.

| Kích thước | Giải pháp 1 (giây) | Giải pháp 2 (giây) | Số thao tác GP1 | Số thao tác GP2 |
|---|---|---|---|---|
| 1.000 tầng | 0,00057 | 0,00024 | 2001 | 2001 |
| 2.000 tầng | 0,00120 | 0,00048 | 4001 | 4001 |
| 4.000 tầng | 0,00255 | 0,00103 | 8001 | 8001 |
| Phẳng 100.000 ký tự | 0,01170 | 0,00456 | 100000 | 100000 |

Phiên bản Python và máy đo: Python 3.12.3, Linux x86_64 (6.18, glibc 2.39), Intel Xeon @ 2,10 GHz, 1 lõi (môi trường sandbox). Chạy lại bằng `python bench.py`; con số tuyệt đối thay đổi theo máy, tỉ lệ thì ổn định.

Nhận xét: số thao tác hai bên bằng nhau (tuyến tính theo n, gấp đôi khi n gấp đôi) vì cùng sao chép dữ liệu như nhau; khác biệt về thời gian chủ yếu do chi phí gọi hàm của v1 so với một vòng lặp của v2 (v2 nhanh hơn khoảng 2,3–2,5 lần).

## 5. So sánh

| Tiêu chí | Giải pháp 1 (đệ quy) | Giải pháp 2 (ngăn xếp) |
|---|---|---|
| Thời gian (Big-O) | O(n + kết quả × độ sâu) trường hợp xấu nhất; thường O(n + kết quả) | Như GP1 |
| Bộ nhớ phụ (Big-O) | O(độ sâu) khung gọi trên ngăn xếp của Python (bị chặn ~1.000) | O(độ sâu) trên heap, không bị chặn cứng |
| Kết quả đo | Chạy đúng nhưng chậm hơn ~2,4 lần; lồng ≥ 1.000 tầng (mặc định) báo `RecursionError`: 995 tầng còn chạy, 1.000 thì lỗi | Nhanh hơn; 3.000 tầng chạy bình thường |
| Dễ đọc, dễ bảo trì | Dễ đọc nhất vì cấu trúc mã khớp cấu trúc cú pháp | Cần theo dõi ngăn xếp, cờ đang đọc số; hơi khó đọc hơn nhưng ngắn và phẳng |
| Phù hợp với bối cảnh | Không: robot dừng giữa chừng nếu chuỗi lồng sâu | Có: đúng yêu cầu "giải nén đúng hoặc từ chối rõ ràng" |

Chọn: **giải pháp 2 (ngăn xếp tường minh) cho `route_message`**. Lý do: (1) đề yêu cầu không bao giờ dừng giữa chừng vì lỗi của bộ giải nén, mà chuỗi thực tế có thể lồng 3.000 tầng, vượt xa giới hạn khoảng 1.000 của giải pháp đệ quy; (2) bảng đo cho thấy v2 nhanh hơn và dùng cùng số thao tác; (3) không phải nâng giới hạn đệ quy hay tăng kích thước ngăn xếp của luồng, vốn tốn bộ nhớ trên robot có bộ nhớ hạn chế. Giải pháp 1 được giữ lại để đối chiếu kết quả (200 chuỗi ngẫu nhiên trong test, thêm 20.000 chuỗi ngẫu nhiên có cả chuỗi sai đều cho kết quả giống nhau, kể cả việc có báo lỗi hay không).

Giới hạn còn lại (ngoài phạm vi đề): chuỗi như `99999999[R]` sinh kết quả rất lớn, tốn bộ nhớ theo độ dài kết quả; nếu cần, có thể thêm ngưỡng độ dài tối đa trước khi lặp.

## 6. Chạy tay `2[L3[R]]D`

Giải pháp 1 (mỗi lời gọi ghi dạng `parse(vị trí)`; chuỗi có chỉ số: `2`0 `[`1 `L`2 `3`3 `[`4 `R`5 `]`6 `]`7 `D`8):

| Ký tự | Giải pháp 1 | Giải pháp 2 (ngăn xếp; mảnh tầng hiện tại) |
|---|---|---|
| `2` (0) | `parse(0)` đọc số k=2, thấy `[` ở 1 | k=2, đang đọc số; ngăn xếp `[]`, mảnh `[]` |
| `[` (1) | gọi `parse(2)` (tầng 1), pieces `[]` | đẩy `(2, [])`; ngăn xếp `[(2,[])]`, mảnh `[]`, k=0 |
| `L` (2) | tầng 1: pieces `["L"]` | mảnh `["L"]` |
| `3` (3) | tầng 1: đọc k=3, thấy `[` ở 4 | k=3 |
| `[` (4) | gọi `parse(5)` (tầng 2), pieces `[]` | đẩy `(3, ["L"])`; ngăn xếp `[(2,[]), (3,["L"])]`, mảnh `[]` |
| `R` (5) | tầng 2: pieces `["R"]` | mảnh `["R"]` |
| `]` (6) | tầng 2 trả `("R", 7)`; tầng 1 ghép `"R"*3` → pieces `["L","RRR"]` | pop `(3,["L"])`; cha = `["L","RRR"]`; ngăn xếp `[(2,[])]` |
| `]` (7) | tầng 1 trả `("LRRR", 8)`; tầng 0 ghép `"LRRR"*2` → pieces `["LRRRLRRR"]` | pop `(2,[])`; cha = `["LRRRLRRR"]`; ngăn xếp `[]` |
| `D` (8) | tầng 0: pieces `["LRRRLRRR","D"]`; hết chuỗi, không ở trong ngoặc → trả `"LRRRLRRRD"` | mảnh `["LRRRLRRR","D"]`; ngăn xếp rỗng, không đang đọc số → `"LRRRLRRRD"` |

Độ sâu lồng lớn nhất mỗi giải pháp chịu được: giải pháp 1 khoảng 995 tầng với giới hạn đệ quy mặc định của Python (1.000 tầng đã báo `RecursionError`; nâng giới hạn thì tăng được nhưng tốn bộ nhớ ngăn xếp và có nguy cơ làm sập tiến trình); giải pháp 2 không bị chặn bởi giới hạn đệ quy, chỉ bị chặn bởi bộ nhớ heap (đã kiểm chứng 3.000 và 4.000 tầng).

## 7. Bộ kiểm tra đã chạy

`python lenh_robot.py` in đúng 9 dòng của kịch bản chạy thử; `pytest -q`: 6 passed. Thêm: `01[R]` → `1 bước: R`, `00[R]` bị từ chối, `""` → `0 bước: `, `2[2]` và `R][` bị từ chối.
