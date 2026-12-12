from collections import defaultdict

from common import subscribe

courses = defaultdict(list)  # student id -> list of courses


def handle(tb, naive):
    if tb["ma_mon"] not in courses[tb["ma_sv"]]:  # adding an existing course changes nothing: idempotent by nature
        courses[tb["ma_sv"]].append(tb["ma_mon"])
    print(f"[tkb] Thêm {tb['ma_mon']} cho {tb['ma_sv']}. Danh sách môn: {courses[tb['ma_sv']]}")


subscribe("tkb", handle)
