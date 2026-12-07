# Mask audit · A-0002 · decision 3/4

Người dùng: Lo lx-0260 bi tre, doi sang xe khac phu hop giup toi.

## Phần được tính loss (37 / 1194 token)

```text
<tool_call>
{"name": "assign_vehicle", "arguments": {"shipment_id": "LX-0260", "vehicle_id": "XL-89"}}
</tool_call><|im_end|>
```

## Phần bị loại khỏi loss (trích)

```text
"customer_id": "C-002", "origin_hub": "CT1", "dest_city": "Cần Thơ", "status": "in_transit", "cold_chain": 0, "weight_kg": 1800, "promised_date": "2027-03-13", "vehicle_id": "XL-90"}
</tool_response><|im_end|>
<|im_start|>assistant
<tool_call>
{"name": "find_vehicles", "arguments": {"hub": "CT1", "vehicle_type": "truck", "min_capacity_kg": 1800}}
</tool_call><|im_end|>
<|im_start|>user
<tool_response>
[{"vehicle_id": "XL-89", "type": "truck", "capacity_kg": 3000}, {"vehicle_id": "XL-87", "type": "truck", "capacity_kg": 5000}]
</tool_response><|im_end|>
<|im_start|>assistant
<think>

</think>


```

| Kiểm tra | Kết quả |
|---|---|
| Tool result có bị tính loss không | False |
| Prompt lúc inference là prefix của text training | True |
| Số token supervised theo mode | {'decision': 37, 'all-assistant': 106, 'everything': 1194} |
| Render cả trajectory: số lượt có prefix đúng | 1/4 |

## Nhận xét của bạn

Chỉ 37/1194 token (3.1%) mang loss: đúng một khối `<tool_call>…</tool_call><|im_end|>` của quyết định thứ 3 (`assign_vehicle` LX-0260 → XL-89). Toàn bộ system prompt (luật + schema tool), câu của user, hai lượt gọi tool trước đó và mọi `<tool_response>` đều là context màu xám, nên model đọc chúng nhưng không bị phạt khi "đoán sai" chúng.
Tool result bị loại vì đó là lời của thế giới (database SQLite trả về), không phải thứ model được phép tự viết. Nếu tính loss lên nó, model sẽ học cách bịa ra observation (ví dụ tự viết danh sách xe XL-89/XL-87 mà không gọi `find_vehicles`), đúng kiểu hallucinated tool output.
Ở mode `everything`, 1194/1194 token mang loss (gấp ~32 lần). Khi đó gradient bị chi phối bởi việc chép lại system prompt dài và các tool response, còn quyết định thật (tên tool + argument) chỉ chiếm ~3% tín hiệu. Mode `all-assistant` (106 token) cũng có vấn đề: các lượt assistant ở giữa được render KHÔNG có khối think rỗng (`<think></think>`), trong khi lúc inference mọi quyết định đều sinh sau khối đó. Kiểm tra render cả trajectory chỉ cho 1/4 lượt có prompt là prefix đúng, nên lab tách mỗi quyết định thành một dòng để prompt inference luôn là prefix của text train (assert = True).
