"""Add credits x price per student. The default version deduplicates by notification id, persisted to a file.

--naive: no dedup and no state file (starts from zero every run), to reproduce Q3/Q5.
"""
import json
import os
import sys

from common import subscribe

PRICE_PER_CREDIT = 500_000
STATE = "tuition_state.json"
NAIVE = "--naive" in sys.argv

credits = {}  # student id -> total credits
processed = set()  # notification ids already counted
if not NAIVE and os.path.exists(STATE):
    with open(STATE, encoding="utf-8") as f:
        saved = json.load(f)
    credits, processed = saved["credits"], set(saved["processed"])


def save():
    # ponytail: whole state rewritten per message, fine for a lab; use a DB table with a unique id column at scale
    tmp = STATE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"credits": credits, "processed": sorted(processed)}, f)
    os.replace(tmp, STATE)  # atomic: a crash mid-write never leaves a corrupt state file


def handle(tb):
    if not NAIVE and tb["id"] in processed:
        print(f"[hoc-phi] Bỏ qua thông báo trùng {tb['id'][:8]} ({tb['ma_sv']} {tb['ma_mon']})")
        return
    sv = tb["ma_sv"]
    credits[sv] = credits.get(sv, 0) + tb["so_tin_chi"]
    processed.add(tb["id"])
    if not NAIVE:
        save()  # save first; common.py acks only after handle() returns
    total = f"{credits[sv] * PRICE_PER_CREDIT:,}".replace(",", ".")
    print(f"[hoc-phi] {sv} +{tb['so_tin_chi']} TC ({tb['ma_mon']}, mã {tb['id'][:8]}) -> tổng {credits[sv]} TC = {total}đ")


if __name__ == "__main__":
    subscribe("hoc-phi", handle)
