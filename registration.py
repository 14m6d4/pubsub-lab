"""Publisher: send a "student registered for a course" notification, or resend an old one.

  python registration.py SV001 INT3105 3   # send a new notification
  python registration.py --resend <id>     # resend the exact same notification (same id); a unique id prefix is enough
"""
import json
import sys
import uuid

import pika

from common import EXCHANGE, connect, declare_exchange

LOG = "sent.jsonl"
args = sys.argv[1:]
resend = len(args) == 2 and args[0] == "--resend"

if resend:
    try:
        with open(LOG, encoding="utf-8") as f:
            matches = [t for t in map(json.loads, f) if t["id"].startswith(args[1])]
    except FileNotFoundError:
        matches = []
    if len(matches) != 1:
        sys.exit(f"Cần đúng 1 thông báo có mã bắt đầu bằng {args[1]} trong {LOG}, tìm thấy {len(matches)}")
    tb = matches[0]
elif len(args) == 3 and args[2].isdigit() and int(args[2]) > 0:
    tb = {"id": str(uuid.uuid4()), "ma_sv": args[0], "ma_mon": args[1], "so_tin_chi": int(args[2])}
    with open(LOG, "a", encoding="utf-8") as f:  # log before publishing so every sent message can be resent
        f.write(json.dumps(tb, ensure_ascii=False) + "\n")
else:
    sys.exit(__doc__)

conn = connect()
ch = conn.channel()
declare_exchange(ch)
ch.confirm_delivery()  # broker confirms receipt; basic_publish raises on failure
ch.basic_publish(
    EXCHANGE, "", json.dumps(tb, ensure_ascii=False),
    pika.BasicProperties(delivery_mode=2, message_id=tb["id"], content_type="application/json"),  # persistent
)
conn.close()
print(f"[dang-ky] {'gửi lại' if resend else 'đã gửi'}: {tb}")
