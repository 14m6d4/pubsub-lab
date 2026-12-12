"""Q4: a new subscriber (enrollment count per course), added without touching registration.py."""
from collections import defaultdict

from common import subscribe

students = defaultdict(set)  # course id -> set of student ids


def handle(tb, naive):
    students[tb["ma_mon"]].add(tb["ma_sv"])
    print(f"[thong-ke] Sĩ số: { {c: len(s) for c, s in sorted(students.items())} }")


subscribe("thong-ke", handle)
