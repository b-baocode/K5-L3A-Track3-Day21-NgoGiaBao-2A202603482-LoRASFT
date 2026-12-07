# Data card · chỉ cho đường tự do

**Không áp dụng.** Bài này đi đường LogiX (dữ liệu và benchmark có sẵn trong repo), không mang dữ liệu hay benchmark riêng.
Theo README, nhóm đi đường LogiX bỏ qua file này. Tóm tắt dữ liệu đã dùng, để tiện tra cứu:

- **Dữ liệu train:** `data/trajectories.jsonl` (pool N19, synthetic, LogiX-VN là công ty hư cấu; mô tả trong `data/README.md`).
  1058 trajectory → 782 PASS theo checker → 727 sau khử trùng → 1040 row tool-call (mỗi quyết định một row); 3.1% token mang loss.
  Chi tiết config và số dòng: REPORT §2, `results/train_meta.json`.
- **Benchmark:** 60 dev task mỗi contract trong `data/tasks.jsonl`, tách theo `task_id` (script `assert` không có task dev nào vào train);
  chấm bằng checker đọc state cuối của SQLite (tool) và so tập kết quả (SQL). Xem REPORT §3.
- **Regression:** LogiX SQL (contract không được train). Xem REPORT §3 và phần Bonus.
