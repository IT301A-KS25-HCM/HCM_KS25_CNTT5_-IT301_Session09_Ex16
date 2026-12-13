"""Đo thời gian (timeit) và đếm thao tác của hai giải pháp giải nén."""
import sys
import timeit
import platform
import threading
from lenh_robot import decode_v1, decode_v2


def count_v1(commands):
    """Bản đếm của decode_v1: đếm số ký tự phải sao chép khi nối/lặp chuỗi."""
    copied = 0

    def parse(pos, inside):
        nonlocal copied
        pieces = []
        while pos < len(commands):
            c = commands[pos]
            if c in "LRUD":
                pieces.append(c); pos += 1
            elif c.isdigit():
                k = 0
                while commands[pos].isdigit():
                    k = k * 10 + int(commands[pos]); pos += 1
                inner, pos = parse(pos + 1, True)
                copied += len(inner) * k
                pieces.append(inner * k)
            else:
                break
        out = "".join(pieces)
        copied += len(out)
        return out, pos + 1
    return parse(0, False)[0], copied


def count_v2(commands):
    """Bản đếm của decode_v2: đếm số ký tự phải sao chép khi nối/lặp chuỗi."""
    copied = 0
    stack, pieces, k = [], [], 0
    for c in commands:
        if c.isdigit():
            k = k * 10 + int(c)
        elif c == "[":
            stack.append((k, pieces)); pieces = []; k = 0
        elif c == "]":
            t, parent = stack.pop()
            inner = "".join(pieces)
            copied += len(inner) * t + len(inner)
            parent.append(inner * t); pieces = parent
        else:
            pieces.append(c)
    out = "".join(pieces)
    return out, copied + len(out)


def deep(n):
    return "1[" * n + "R" + "]" * n


cases = [("1.000 tầng", deep(1000)), ("2.000 tầng", deep(2000)),
         ("4.000 tầng", deep(4000)), ("phẳng 100.000 ký tự", "LRUD" * 25000)]


def run():
    sys.setrecursionlimit(1_000_000)  # chỉ để ĐO v1; route_message không cần
    for name, s in cases:
        r1 = r2 = None
        t1 = min(timeit.repeat(lambda: decode_v1(s), number=1, repeat=5))
        t2 = min(timeit.repeat(lambda: decode_v2(s), number=1, repeat=5))
        assert decode_v1(s) == decode_v2(s)
        c1 = count_v1(s)[1]; c2 = count_v2(s)[1]
        print(f"| {name} | {t1:.5f} | {t2:.5f} | {c1} | {c2} |")


print(platform.python_version(), platform.platform(), platform.processor())
threading.stack_size(256 * 1024 * 1024)
th = threading.Thread(target=run); th.start(); th.join()
