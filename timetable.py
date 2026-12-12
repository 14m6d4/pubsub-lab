from collections import defaultdict

from common import subscribe

courses = defaultdict(list)  # student id -> list of courses


def handle(tb):
    action = "Đã có" if tb["ma_mon"] in courses[tb["ma_sv"]] else "Thêm"  # re-adding changes nothing: idempotent
    if action == "Thêm":
        courses[tb["ma_sv"]].append(tb["ma_mon"])
    print(f"[tkb] {action} {tb['ma_mon']} cho {tb['ma_sv']}. Danh sách môn: {courses[tb['ma_sv']]}")


subscribe("tkb", handle)
