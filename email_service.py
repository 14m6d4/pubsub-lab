from common import subscribe


def handle(tb, naive):
    print(f"[email] Đã gửi email cho SV {tb['ma_sv']}: đăng ký môn {tb['ma_mon']} thành công (mã {tb['id'][:8]})")


subscribe("email", handle)
