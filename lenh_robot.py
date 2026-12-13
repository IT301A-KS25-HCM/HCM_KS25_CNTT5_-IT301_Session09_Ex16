"""Giải nén chuỗi lệnh di chuyển cho robot xếp hàng trong kho Tiki."""


ERROR_MESSAGE = "Chuỗi lệnh không hợp lệ"
MOVES = "LRUD"
DIGITS = "0123456789"
PREVIEW_STEPS = 12


def decode_v1(commands):
    """Chuỗi lệnh đầy đủ sau khi giải nén; k[...] nghĩa là lặp k lần phần trong ngoặc; sai cú pháp báo ValueError("Chuỗi lệnh không hợp lệ").

    Giải pháp 1 - đệ quy xuống dần: mỗi cặp ngoặc là một lời gọi đệ quy con, nhận lại
    (chuỗi đã giải nén, vị trí kế tiếp). Mỗi ký tự đọc đúng một lần.
    Thời gian O(n + độ dài kết quả x độ sâu) trong trường hợp xấu nhất (mỗi tầng sao chép
    kết quả của nó), thường là O(n + kết quả). Bộ nhớ phụ O(độ sâu) khung gọi.
    Hạn chế: độ sâu lồng bị giới hạn bởi giới hạn đệ quy của Python (mặc định ~1000),
    nên chuỗi lồng 3.000 tầng gây RecursionError -> không dùng cho robot.
    """

    def parse_sequence(pos, inside_brackets):
        """Đọc từ pos tới ']' tương ứng (hoặc hết chuỗi nếu ở ngoài cùng)."""
        pieces = []
        while pos < len(commands):
            char = commands[pos]
            if char in MOVES:
                pieces.append(char)
                pos += 1
            elif char in DIGITS:
                repeat = 0
                while pos < len(commands) and commands[pos] in DIGITS:
                    repeat = repeat * 10 + int(commands[pos])
                    pos += 1
                # Số phải dương và đi kèm ngay một dấu '['.
                if repeat == 0 or pos >= len(commands) or commands[pos] != "[":
                    raise ValueError(ERROR_MESSAGE)
                inner, pos = parse_sequence(pos + 1, True)
                pieces.append(inner * repeat)
            elif char == "]":
                if not inside_brackets:  # ngoặc đóng thừa
                    raise ValueError(ERROR_MESSAGE)
                return "".join(pieces), pos + 1
            else:  # '[' không có số đứng trước, hoặc ký tự lạ
                raise ValueError(ERROR_MESSAGE)
        if inside_brackets:  # hết chuỗi mà chưa gặp ']' -> thiếu ngoặc đóng
            raise ValueError(ERROR_MESSAGE)
        return "".join(pieces), pos

    result, _ = parse_sequence(0, False)
    return result


def decode_v2(commands):
    """Cùng kết quả với decode_v1, cài theo giải pháp thứ hai.

    Giải pháp 2 - ngăn xếp tường minh (vòng lặp, không đệ quy): mỗi '[' đẩy (số lần lặp,
    danh sách mảnh của tầng đang dựng) vào ngăn xếp; ']' lấy tầng trên cùng ra, lặp phần
    đã dựng rồi nối vào tầng cha. Mỗi ký tự được xử lý một lần.
    Thời gian O(n + độ dài kết quả x độ sâu) trong trường hợp xấu nhất, thường O(n + kết quả).
    Bộ nhớ phụ O(độ sâu) nằm trên heap nên không có giới hạn đệ quy -> chịu được 3.000 tầng.
    """
    stack = []  # mỗi phần tử: (số lần lặp, danh sách mảnh của tầng cha)
    pieces = []  # các mảnh của tầng hiện tại
    repeat = 0  # số đang đọc dở; 0 nghĩa là chưa có chữ số nào (số hợp lệ luôn > 0)
    reading_number = False
    for char in commands:
        if char in DIGITS:
            repeat = repeat * 10 + int(char)
            reading_number = True
        elif char == "[":
            if not reading_number or repeat == 0:  # thiếu số hoặc số 0
                raise ValueError(ERROR_MESSAGE)
            stack.append((repeat, pieces))
            pieces = []
            repeat = 0
            reading_number = False
        else:
            if reading_number:  # chữ số không có '[' đi kèm (3R, 2]...)
                raise ValueError(ERROR_MESSAGE)
            if char in MOVES:
                pieces.append(char)
            elif char == "]":
                if not stack:  # ngoặc đóng thừa
                    raise ValueError(ERROR_MESSAGE)
                times, parent_pieces = stack.pop()
                parent_pieces.append("".join(pieces) * times)
                pieces = parent_pieces
            else:  # ký tự lạ
                raise ValueError(ERROR_MESSAGE)
    if reading_number or stack:  # số ở cuối chuỗi, hoặc còn ngoặc chưa đóng
        raise ValueError(ERROR_MESSAGE)
    return "".join(pieces)


def route_message(commands):
    """Thông báo cho bảng điều khiển robot, dùng giải pháp đã chọn.

    Dùng decode_v2 (ngăn xếp tường minh) vì không phụ thuộc giới hạn đệ quy: chuỗi lồng
    3.000 tầng vẫn giải nén được, và không bao giờ ném lỗi nào ngoài ValueError đã bắt ở đây.
    Chỉ in tối đa PREVIEW_STEPS bước đầu. Thời gian O(n + kết quả), bộ nhớ phụ O(độ sâu).
    """
    try:
        steps = decode_v2(commands)
    except ValueError as error:
        return f"Từ chối: {error}"
    preview = steps[:PREVIEW_STEPS] + ("..." if len(steps) > PREVIEW_STEPS else "")
    return f"{len(steps)} bước: {preview}"


if __name__ == "__main__":
    for cmd in ("3[R]U", "2[L3[R]]D", "10[U]", "R2[]L", "3[R", "2]R", "0[R]", "2[x]"):
        print(f"{cmd!r:12} -> {route_message(cmd)}")
    print("Lồng 3.000 tầng:", route_message("1[" * 3000 + "R" + "]" * 3000))
