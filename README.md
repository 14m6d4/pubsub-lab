# Lab Publisher-Subscriber: thông báo đăng ký môn (RabbitMQ)

Bài tập cuối slide *Bonus: Publisher-Subscriber* (Kiến trúc phần mềm, UET). Gồm 4 chương trình Python dùng RabbitMQ, cộng thêm 1 chương trình cho câu 4:

| File | Vai trò | Queue riêng |
|---|---|---|
| `registration.py` | **Đăng ký** (publisher): gửi thông báo khi SV đăng ký môn, hoặc `--resend <mã>` để gửi lại thông báo cũ | – |
| `email_service.py` | **Email**: in "Đã gửi email cho SV ..." | `email` |
| `tuition.py` | **Học phí**: cộng số tín chỉ × 500.000đ cho từng SV, in tổng tiền | `hoc-phi` |
| `timetable.py` | **Thời khóa biểu**: thêm môn vào lịch của SV, in danh sách môn | `tkb` |
| `enrollment_stats.py` | **Thống kê sĩ số** (câu 4): thêm vào mà không sửa `registration.py` | `thong-ke` |
| `common.py` | Kết nối, exchange fanout `dang-ky`, hàm `subscribe()` dùng chung | |

Mỗi thông báo gồm `id` (UUID, mã riêng của thông báo), `ma_sv`, `ma_mon`, `so_tin_chi`.

```
registration ──► exchange "dang-ky" (fanout) ──┬─► queue email    ──► email_service
                                               ├─► queue hoc-phi  ──► tuition
                                               ├─► queue tkb      ──► timetable
                                               └─► queue thong-ke ──► enrollment_stats
```

## Chạy

```bash
docker compose up -d                 # RabbitMQ, web UI: http://localhost:15672 (guest/guest)
pip install -r requirements.txt
python test_tuition.py               # tự kiểm tra: thông báo trùng chỉ được cộng 1 lần

python email_service.py              # mỗi subscriber một terminal
python tuition.py
python timetable.py
python registration.py SV001 INT3105 3
python registration.py --resend <mã> # gửi lại thông báo cũ (lấy mã trong sent.jsonl)
```

Mặc định là bản **đã sửa**: queue durable, message persistent, ack thủ công, Học phí chống trùng theo mã thông báo (lưu trong `tuition_state.json`). Hai cờ dùng để tái hiện lỗi:

- `--queue <tên>`: dùng chung một queue thay vì queue riêng (câu 2)
- `--naive`: queue tạm (exclusive, mất khi tắt chương trình) + auto-ack + không chống trùng, không đọc/ghi file trạng thái (câu 3, 5)

Ảnh trong `evidence/` được dựng từ output thật của các chương trình (log gốc ở `evidence/*.txt`). Ảnh `*-ui.png` là trang quản trị RabbitMQ chụp lúc chạy. Mỗi kịch bản chạy trên trạng thái sạch: trước mỗi câu đã xoá các queue và file `sent.jsonl`, `tuition_state.json` của lần chạy trước. Dòng bắt đầu bằng `# chú thích` là ghi chú thêm, không phải output.

## Trả lời câu hỏi

### 1. Đăng ký 1 môn: Email, Học phí, Thời khóa biểu có đều nhận được thông báo không?

**Có, cả ba đều nhận.** `registration.py` chỉ publish **một lần** vào exchange fanout `dang-ky`. Exchange chép message vào **mọi** queue đang bind với nó (`email`, `hoc-phi`, `tkb`), nên mỗi subscriber nhận một bản riêng. Publisher không biết có bao nhiêu bên nhận.

![Câu 1](evidence/q1.png)

### 2. Nếu cả 3 chương trình cùng đọc một hàng đợi thì chuyện gì xảy ra? Vì sao?

**Mỗi thông báo chỉ đến tay một chương trình.** Gửi 3 thông báo thì Email nhận cái thứ nhất, Học phí cái thứ hai, TKB cái thứ ba. Kết quả: SV002 không nhận được email, SV001 không bị tính học phí, v.v.

Lý do: exchange chỉ chép message vào từng **queue**, còn bên trong một queue thì mỗi message chỉ giao cho **một** consumer (RabbitMQ chia lần lượt round-robin). Đây là mẫu *competing consumers*, dùng để chia tải giữa các bản sao của **cùng một** dịch vụ, không phải pub/sub. Muốn mọi bên đều nhận thì mỗi subscriber phải có queue riêng.

![Câu 2 - terminal](evidence/q2.png)
![Câu 2 - RabbitMQ UI: chỉ còn 1 queue "chung"](evidence/q2-ui.png)

### 3. Tắt Học phí, đăng ký 5 môn rồi bật lại: Học phí có nhận đủ 5 không? Nếu mất thì sửa thế nào?

**Bản naive: mất cả 5.** Học phí dùng queue tạm (exclusive, tên ngẫu nhiên `amq.gen-...`). Khi chương trình tắt, queue bị xoá. Lúc gửi 5 thông báo, fanout không có queue nào của Học phí để chép vào nên RabbitMQ bỏ luôn message. Bật lại thì Học phí tạo queue mới, rỗng (lệnh `list_queues` lúc Học phí tắt không in ra queue nào).

![Câu 3 - bản naive](evidence/q3a.png)

**Cách sửa (bản mặc định): nhận đủ 5, tổng 15 TC = 7.500.000đ.**

- **Queue có tên cố định, durable** (`hoc-phi`): queue vẫn tồn tại khi Học phí tắt, nên message nằm chờ trong queue (ảnh UI: `hoc-phi` có 5 message *Ready*).
- **Message persistent** (`delivery_mode=2`) + queue durable: message còn nguyên kể cả khi **RabbitMQ khởi động lại** (`docker restart rabbit` xong vẫn còn 5).
- **Ack thủ công**: chỉ ack sau khi xử lý xong. Nếu Học phí chết giữa chừng, message chưa ack sẽ được giao lại thay vì mất.

Điều kiện: queue `hoc-phi` phải được khai báo và bind vào exchange **trước** khi có thông báo, tức là Học phí đã chạy ít nhất một lần (hoặc queue được tạo sẵn khi triển khai). Thông báo gửi lúc queue chưa tồn tại thì fanout không có chỗ để chép, nên vẫn mất.

![Câu 3 - bản đã sửa](evidence/q3b.png)
![Câu 3 - RabbitMQ UI: 5 message chờ trong queue hoc-phi](evidence/q3-ui.png)

### 4. Muốn thêm chương trình Thống kê sĩ số từng môn, có phải sửa chương trình Đăng ký không?

**Không.** Chỉ cần viết `enrollment_stats.py`: chương trình này tự khai báo queue `thong-ke` và bind vào exchange `dang-ky`. `registration.py` không đổi một dòng nào, vì publisher chỉ biết exchange, không biết ai đang nghe. Thêm hay bớt subscriber đều không ảnh hưởng publisher (đây là ưu điểm chính của Pub/Sub).

![Câu 4](evidence/q4.png)

### 5. Một thông báo bị gửi 2 lần: học phí có bị cộng 2 lần không? Sửa thế nào?

**Bản naive: có, bị cộng 2 lần** (3 TC thành 6 TC = 3.000.000đ). Trong ảnh, bản trùng đến từ **publisher gửi lại** (`--resend`, cùng mã). Ngoài ra, khi dùng ack thủ công để không mất message (câu 3), RabbitMQ giao theo kiểu "ít nhất một lần" (at-least-once): consumer xử lý xong nhưng chết trước khi kịp ack thì broker sẽ giao lại. Tức là sửa câu 3 xong thì trùng là chuyện chắc chắn gặp. Học phí cộng tiền mỗi lần nhận nên không idempotent.

![Câu 5 - bản naive](evidence/q5a.png)

**Cách sửa: làm subscriber idempotent.** Mỗi thông báo có `id` riêng. Học phí lưu tập `id` đã xử lý **cùng lúc** với số tín chỉ vào `tuition_state.json` (ghi atomic qua file tạm + `os.replace`), và chỉ ack **sau khi** đã lưu. Gặp `id` đã có thì bỏ qua. Vì lưu ra file nên vẫn chống trùng được sau khi Học phí khởi động lại. Email và TKB không cần sửa: thêm một môn đã có vào TKB thì không đổi gì (in "Đã có ..."), còn gửi email trùng chỉ gây phiền chứ không sai dữ liệu. `test_tuition.py` kiểm tra lại việc chống trùng, kể cả sau khi khởi động lại.

![Câu 5 - bản đã sửa](evidence/q5b.png)
