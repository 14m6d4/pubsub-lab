"""Add credits x price per student. The default version deduplicates by notification id, persisted to a file."""
import json
import os

from common import subscribe

PRICE_PER_CREDIT = 500_000
STATE = "tuition_state.json"

if os.path.exists(STATE):
    with open(STATE, encoding="utf-8") as f:
        state = json.load(f)
else:
    state = {"processed": [], "credits": {}}


def handle(tb, naive):
    if not naive and tb["id"] in state["processed"]:
        print(f"[hoc-phi] Bỏ qua thông báo trùng {tb['id'][:8]} ({tb['ma_sv']} {tb['ma_mon']})")
        return
    sv = tb["ma_sv"]
    state["credits"][sv] = state["credits"].get(sv, 0) + tb["so_tin_chi"]
    state["processed"].append(tb["id"])
    if not naive:  # save state first, ack afterwards (in common.py)
        with open(STATE, "w", encoding="utf-8") as f:
            json.dump(state, f)
    total = f"{state['credits'][sv] * PRICE_PER_CREDIT:,}".replace(",", ".")
    print(f"[hoc-phi] {sv} +{tb['so_tin_chi']} TC ({tb['ma_mon']}, mã {tb['id'][:8]}) -> tổng {state['credits'][sv]} TC = {total}đ")


subscribe("hoc-phi", handle)
