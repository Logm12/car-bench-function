# Tuần 3: When2Call Decision Layer

Dynamic binding đi qua một model call có cấu trúc:

1. Decision step chọn một trong bốn trạng thái When2Call.
2. Nếu chọn `CALL_TOOLS`, decision trả về exact tool name từ Registry.
3. Agent chỉ nhận full schema của các tool đã chọn qua `bind_tools`.

Decision retry một lần khi output sai schema. Nếu vẫn lỗi, luồng chuyển sang hỏi lại; không fallback bind toàn bộ tool.

Decision hỗ trợ nhiều tool cho yêu cầu độc lập như vừa chỉnh điều hòa vừa phát nhạc. Tên tool bịa bị Pydantic loại trước khi đến Agent.

## Paper liên quan

[When2Call](https://arxiv.org/abs/2504.18851) cung cấp task formulation về khi nào gọi tool, hỏi lại hoặc thừa nhận tool không đáp ứng.
