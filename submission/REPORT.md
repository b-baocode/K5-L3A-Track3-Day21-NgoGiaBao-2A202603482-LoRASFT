# LAB 21 · Báo cáo (1 trang)

Nhóm: Ngô Gia Bảo (cá nhân) · Máy: laptop Windows 11, GPU NVIDIA RTX 4050 Laptop 6 GB (bf16) · Adapter: **live** do tôi train
Đường: LogiX · Model: Qwen/Qwen3-0.6B
Repo: K5-L3A-Track3-Day21-NgoGiaBao-2A202603482-LoRASFT · Thành viên và đóng góp: xem `TEAM.md`
Link adapter / GGUF: [Google Drive](https://drive.google.com/drive/folders/19F8atE1_1saFfPLkRDLGcZpo2hioQl0P?usp=sharing) (`n21-lora-adapter.zip` + `n21-Q4_K_M.gguf`; f16/Q8_0 tái tạo bằng `steps/4_export.py`) · Công cụ AI đã dùng: Claude Code (Claude Opus) để cài môi trường, chạy script, sửa lỗi Windows và soạn nháp báo cáo. Mọi số liệu lấy từ `results/`.

## 1 · Mask audit
Ở row mẫu A-0002 (quyết định 3/4), chỉ 37/1194 token (3.1%) mang loss: đúng một khối `<tool_call>…</tool_call><|im_end|>`. System prompt, câu user, các lượt gọi tool trước và mọi `<tool_response>` đều là context. Tool result bị loại vì đó là lời của database chứ không phải của model; train lên nó là dạy model bịa observation. Mode `everything` tính loss trên 1194/1194 token, nên quyết định thật bị át bởi việc chép prompt. Render cả trajectory thành một dòng chỉ cho 1/4 lượt có prompt inference là prefix (do khối think rỗng của Qwen3), vì vậy pipeline tách mỗi quyết định một dòng.

## 2 · Train
Config: r = 16, α = 32, dropout 0.05, target all-linear (attention + MLP), lr 2e-4 cosine, warmup 10, 1 epoch, effective batch 8 (2 × accum 4), max_length 1536, seed 21 · 10,092,544 tham số train (1.67%) · rows: **1040** (pool 1058 → 782 PASS → 727 sau khử trùng → 1040 quyết định tool-call; split theo `task_id`, script `assert` không có task dev nào vào train) · 130 step · thời gian: **15.4** phút.
Loss giảm từ 0.682 (step 5) xuống khoảng 0.001–0.02 từ step 30 trở đi (`results/train_meta.json`). Loss thấp chỉ cho thấy model chép lại được các quyết định trong dữ liệu train có cấu trúc rất đều. Nó không cho biết model có làm đúng luật vận hành trên task mới hay không, và cũng không cho biết có làm hỏng SQL không. Vì vậy tôi không chọn adapter theo loss mà kết luận bằng bước 3.

## 3 · Base vs adapted trên cùng dev task IDs (k = 3)

60 dev task mỗi contract, cùng `task_ids` cho base và adapted, temperature 0.7, 3 lượt mỗi task. Mọi run đều có nhãn `live`; adapter do tôi train (`adapter_origin: student`).

| | prompt | pass^k | tokens / solved |
|---|---|---|---|
| base (prompt tốt nhất) | few | 0.27 (0.2667) | 13581 |
| adapted | zero | 0.98 (0.9833) | 3415 |
| regression: contract còn lại (SQL, few-shot cả hai) | base → adapted | 0.10 → 0.35 | 1744 → 1207 |

Thêm: base zero-shot pass^k 0.07 (0.0667), tokens/solved 16387. Base few-shot là baseline mạnh nhất nên dùng để so.

Kết luận: Trên contract A (tool-call), adapter dùng prompt zero thắng rõ prompt tốt nhất của base: pass^3 0.27 → 0.98 (59/60 task đúng cả 3 lượt; lượt hỏng duy nhất là thiếu ticket). Số token mỗi lượt giải được giảm khoảng 4 lần, vì prompt zero ngắn hơn few-shot (1056 so với 1916 token/call) và vì ít lượt hỏng. Base thất bại chủ yếu do bỏ qua luật: không gọi `get_shipment` trước khi trả lời, không đổi trạng thái xe, không tạo ticket. Adapter học đúng chuỗi hành động (trung bình 3.1 lượt mỗi episode so với 2.0 của base).
Regression trên contract B (SQL, không được train) **không bị hỏng** mà còn tăng: pass^3 0.10 → 0.35, format 0.70 → 0.97. Phần lớn mức tăng đến từ format: lượt base trượt vì "sai format: cần đúng một khối sql" là 54/180, adapted chỉ 6/180. Lỗi "kết quả lệch" vẫn còn nhiều (ví dụ lọc theo `hubs.city` thay vì `hubs.code`). Tôi hiểu là adapter làm model kỷ luật hơn về cách kết thúc câu trả lời (một khối rồi dừng ở `<|im_end|>`), chứ chưa viết SQL đúng hơn nhiều. Đây là suy luận từ bảng lỗi, chưa có thí nghiệm kiểm chứng riêng.

## 4 · Export
Merge (W + α/r·BA) → `convert_hf_to_gguf.py` (llama.cpp b12977) → f16 → `llama-quantize` Q8_0 / Q4_K_M → `llama-server --jinja` (CUDA, `-ngl 99`) → chạy lại 30 dev task tool đầu tiên, k = 3, prompt zero, cùng task IDs (`same_task_ids: true`).

| file | MB | pass^k |
|---|---|---|
| trước export (HF, cùng 30 task) | — | 1.00 |
| n21-f16.gguf | 1198.2 | 1.00 |
| n21-Q8_0.gguf | 639.4 | 1.00 |
| n21-Q4_K_M.gguf | 396.7 | 0.93 (0.9333) |

f16 và Q8_0 không mất gì so với trước export (30/30 task, 90/90 lượt PASS). Q4_K_M mất 2/30 task (pass^1 0.9778, 2 lượt hỏng đều là "số xe bị đổi trạng thái = 0, cần 1", tức bỏ bước `assign_vehicle`), nên lượng tử 4-bit làm hỏng nhẹ đúng phần quyết định nhiều bước. GGUF có mang chat template (`template_in_gguf: true`, 4168 ký tự) và llama-server dùng chính template đó, kèm `chat_template_kwargs: enable_thinking=false` như lúc train. Lưu ý: tập 30 task này là tập con mà bản HF làm đúng 100%, nên chưa thấy được export có sửa được lỗi nào không.

## 5 · Điều tôi chưa chắc
- **Nhiễu sampling:** chỉ 60 task, k = 3, một seed train. Một lần chạy base tool zero bị huỷ giữa chừng (batch 16 tràn VRAM, phải chạy lại với `--batch 4`) đã cho pass^3 0.0833, còn lần chạy chính thức cho 0.0667. Vậy khác biệt ±1 task là nhiễu. Khoảng cách 0.27 → 0.98 lớn hơn nhiều so với mức nhiễu đó, nhưng regression +0.25 trên SQL nên được đo lại với nhiều seed.
- **Batch ảnh hưởng seed:** seed sinh của mỗi chunk phụ thuộc vào batch size, nên kết quả lặp lại chỉ đúng khi cùng `--batch 4`.
- **Dev cùng phân phối với train:** dev là task synthetic sinh cùng generator với train (khác `task_id`, cùng mẫu câu). pass^3 0.98 nói adapter làm tốt task LogiX, chưa nói nó tổng quát sang câu hỏi viết khác kiểu.
- **Checker:** checker v3 đọc state cuối của DB và chặn một số lỗ, nhưng vẫn có thể có lỗ chưa biết (xem lịch sử checker trong `data/README.md`).
- **Môi trường Windows:** tôi phải tắt hub kernels (`USE_HUB_KERNELS=NO`, vì kernel liger cần triton) và bật `PYTHONUTF8=1` để script đọc JSON tiếng Việt. Cả hai chỉ đổi cách chạy, không đổi phép đo. llama.cpp dùng bản build Windows CUDA b12977 tải thủ công (script chỉ tự tải bản Linux).

## Bonus
Mọi run bonus đều `live`, k = 3, temperature 0.7, chạy trên cùng 60 dev task mỗi contract như §3 (đã kiểm tra `task_ids` trùng nhau). Số liệu nằm trong `results/bonus/` (script `steps/bonus_eval.py`, `steps/bonus_base_sql_zero.py`). Base dùng lại số của §3, trừ base·sql·zero được chạy thêm.

| adapter | tham số train | rows · phút | tool·zero pass^k | sql·few pass^k | sql·zero pass^k |
|---|---|---|---|---|---|
| base (không adapter) | — | — | 0.07 (few: 0.27) | 0.10 | 0.00 |
| all-linear r=16 α=32, tool (§3) | 10,092,544 | 1040 · 15.4 | 0.98 | 0.35 | — |
| q_proj,v_proj r=64 α=128, tool | 9,175,040 | 1040 · 31.4 | 0.97 (0.9667) | 0.15 | — |
| all-linear r=16 α=32, tool + sql | 10,092,544 | 1407 · 22.4 | 0.98 | 0.63 (0.6333) | 0.97 (0.9667) |

**`--target q_proj,v_proj` so với all-linear (+3).** Để số tham số tương đương, tôi chọn r=64 (9.2M so với 10.1M) và giữ α/r = 2. Trên contract được train, hai cách gần như bằng nhau: tool 0.97 so với 0.98, chênh 1 task, nằm trong mức nhiễu ở §5. Khác biệt nằm ở contract không train: SQL chỉ còn 0.15 (all-linear 0.35, base 0.10), và lỗi chuyển sang "SQL lỗi" (cột mơ hồ `status`: 22 lượt, cột không tồn tại: 17 lượt). "LoRA Without Regret" nói chỉ adapt attention kém hơn adapt cả MLP dù cùng số tham số. Ở đây tôi chưa thấy khác biệt trên task chính (task quá dễ ở mức 0.97–0.98), nhưng thấy rõ ở khả năng giữ hoặc chuyển giao sang SQL. Thêm nữa, r=64 chỉ trên q,v train chậm gấp đôi (31.4 so với 15.4 phút) trên máy tôi.

**Train cả hai contract `--contracts tool sql` (+5).** Thêm 367 row SQL không làm giảm tool (0.98 bằng adapter chỉ-tool), còn SQL zero tăng từ 0.00 lên 0.97. Lúc này **không còn contract LogiX nào chưa được train**, nên "regression" theo nghĩa §3 (đo thứ adapter không thấy) không còn đo được trong repo. Những gì đo được: (1) **interference** giữa hai contract: tool của adapter-both so với adapter chỉ-tool là 0.98 → 0.98, không mất; (2) mỗi contract trên dev held-out so với prompt tốt nhất của base. Muốn đo regression thật thì cần một benchmark thứ ba không train (ví dụ câu hỏi kiến thức chung hoặc một bộ `--regress <benchmark>` của đường tự do). Tôi chưa chạy bộ đó, nên chưa nói được adapter-both có làm hỏng khả năng chung của model hay không. Một điểm đáng chú ý: sql·few (0.63) thấp hơn sql·zero (0.97). Adapter được train với prompt zero, nên ví dụ few-shot giờ làm prompt lệch khỏi phân phối train.

**Export với `--no-template-kwargs` (+2)** (`results/bonus/export-no-template-kwargs.json`, cùng 30 task như §4):

| file | gửi `enable_thinking=false` | không gửi |
|---|---|---|
| n21-f16.gguf | 1.00 | 0.23 (0.2333) |
| n21-Q4_K_M.gguf | 0.93 | 0.23 (0.2333) |

Không gửi kwarg thì template trong GGUF không chèn khối `<think>\n\n</think>` rỗng sau `<|im_start|>assistant`. Prompt khi đó không còn là prefix của text lúc train (đúng điều mask audit kiểm). Model bắt đầu viết nội dung trong `<think>`: số token sinh trung bình mỗi lượt tăng từ 93 lên 247, và lỗi chính là "không có câu trả lời cuối" (42/90 lượt ở f16), do hết `max_tokens` trước khi kịp trả lời hoặc gọi tool sai luật. Tức là cùng một file weights, chỉ khác một tham số template, điểm rơi từ 1.00 xuống 0.23. Đây là lý do phải chạy lại dev sau export và phải giữ template giống lúc train.
