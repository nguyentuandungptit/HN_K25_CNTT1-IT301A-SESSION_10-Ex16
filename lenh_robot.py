"""Giải nén chuỗi lệnh di chuyển cho robot xếp hàng trong kho Tiki."""

_VALID_MOVES = frozenset(("L", "R", "U", "D"))
_INVALID_MESSAGE = "Chuỗi lệnh không hợp lệ"


def _decode_recursive_block(commands, pos, inside_bracket):
    """Giải nén một đoạn lệnh từ vị trí pos bằng đệ quy theo chỉ số."""
    parts = []
    n = len(commands)

    while pos < n:
        ch = commands[pos]
        if ch in _VALID_MOVES:
            parts.append(ch)
            pos += 1
        elif "0" <= ch <= "9":
            count = 0
            while pos < n and "0" <= commands[pos] <= "9":
                count = count * 10 + int(commands[pos])
                pos += 1
            if count == 0 or pos >= n or commands[pos] != "[":
                raise ValueError(_INVALID_MESSAGE)
            sub_decoded, pos = _decode_recursive_block(commands, pos + 1, True)
            parts.append(sub_decoded * count)
        elif ch == "]":
            if not inside_bracket:
                raise ValueError(_INVALID_MESSAGE)
            return "".join(parts), pos + 1
        else:
            raise ValueError(_INVALID_MESSAGE)

    if inside_bracket:
        raise ValueError(_INVALID_MESSAGE)
    return "".join(parts), pos


def decode_v1(commands):
    """
    Chuỗi lệnh đầy đủ sau khi giải nén; k[...] nghĩa là lặp k lần phần trong ngoặc;
    sai cú pháp báo ValueError("Chuỗi lệnh không hợp lệ").

    Ý tưởng (Giải pháp 1 - Đệ quy theo chỉ số):
        Duyệt chuỗi từ trái sang phải bằng chỉ số pos. Khi gặp số nguyên dương k
        theo sau bởi '[', gọi đệ quy để giải nén phần bên trong tới dấu ']'
        tương ứng, nhân bản kết quả k lần rồi nối vào danh sách đệm của tầng hiện tại.
    Độ phức tạp:
        - Thời gian: O(N + M), với N là độ dài chuỗi nén và M là độ dài chuỗi sau giải nén.
        - Bộ nhớ phụ: O(D + M), với D là độ sâu ngoặc lồng nhau (dùng call stack của Python,
          bị giới hạn bởi recursion limit ~1.000 tầng).
    """
    if not isinstance(commands, str):
        raise ValueError(_INVALID_MESSAGE)
    decoded, _ = _decode_recursive_block(commands, 0, False)
    return decoded


def decode_v2(commands):
    """
    Cùng kết quả với decode_v1, cài theo giải pháp thứ hai.

    Ý tưởng (Giải pháp 2 - Ngăn xếp tường minh):
        Dùng ngăn xếp (list) lưu các cặp (bộ_đệm_tầng_trước, số_lần_lặp).
        Duyệt tuyến tính từng ký tự trong một vòng lặp duy nhất:
        - Gặp chữ số: tích lũy hệ số lặp curr_num.
        - Gặp '[': đẩy (curr_parts, curr_num) vào stack và mở bộ đệm mới.
        - Gặp ']': pop tầng trên cùng, ghép chuỗi tầng hiện tại lặp k lần vào tầng trước.
        - Gặp L/R/U/D: thêm vào bộ đệm hiện tại (nếu đang có số chưa mở ngoặc thì báo lỗi).
    Độ phức tạp:
        - Thời gian: O(N + M), với N là độ dài chuỗi nén và M là độ dài chuỗi sau giải nén.
        - Bộ nhớ phụ: O(D + M), với D là độ sâu ngoặc lồng nhau (lưu trên heap,
          không phụ thuộc call stack nên chịu được hàng nghìn tầng lồng nhau).
    """
    if not isinstance(commands, str):
        raise ValueError(_INVALID_MESSAGE)

    stack = []
    curr_parts = []
    curr_num = 0
    has_num = False

    for ch in commands:
        if "0" <= ch <= "9":
            curr_num = curr_num * 10 + int(ch)
            has_num = True
        elif ch == "[":
            if not has_num or curr_num == 0:
                raise ValueError(_INVALID_MESSAGE)
            stack.append((curr_parts, curr_num))
            curr_parts = []
            curr_num = 0
            has_num = False
        elif ch == "]":
            if has_num or not stack:
                raise ValueError(_INVALID_MESSAGE)
            prev_parts, count = stack.pop()
            prev_parts.append("".join(curr_parts) * count)
            curr_parts = prev_parts
        elif ch in _VALID_MOVES:
            if has_num:
                raise ValueError(_INVALID_MESSAGE)
            curr_parts.append(ch)
        else:
            raise ValueError(_INVALID_MESSAGE)

    if has_num or stack:
        raise ValueError(_INVALID_MESSAGE)

    return "".join(curr_parts)


def route_message(commands):
    """
    Thông báo cho bảng điều khiển robot, dùng giải pháp đã chọn (ngăn xếp - decode_v2).

    Ý tưởng:
        Gọi decode_v2 để giải nén an toàn với độ sâu lồng lớn mà không gặp RecursionError.
        Nếu chuỗi sai cú pháp (ValueError), trả về "Từ chối: <thông báo lỗi>".
        Nếu hợp lệ và dài hơn 12 bước, chỉ hiển thị 12 bước đầu kèm "...".
    Độ phức tạp:
        - Thời gian: O(N + M) theo decode_v2.
        - Bộ nhớ phụ: O(D + M) theo decode_v2.
    """
    try:
        decoded = decode_v2(commands)
    except ValueError as err:
        return f"Từ chối: {err}"

    step_count = len(decoded)
    if step_count > 12:
        return f"{step_count} bước: {decoded[:12]}..."
    return f"{step_count} bước: {decoded}"


if __name__ == "__main__":
    for cmd in ("3[R]U", "2[L3[R]]D", "10[U]", "R2[]L", "3[R", "2]R", "0[R]", "2[x]"):
        print(f"{cmd!r:12} -> {route_message(cmd)}")
    print("Lồng 3.000 tầng:", route_message("1[" * 3000 + "R" + "]" * 3000))
