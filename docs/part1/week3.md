# Tuần 3: When2Call Decision Layer

Dynamic binding là kết quả của hai bước model API có cấu trúc:

1. Decision Gate chọn một trong bốn trạng thái When2Call.
2. Nếu chọn `CALL_TOOLS`, Selector chọn exact tool name từ enum Registry.
3. Agent chỉ nhận full schema của các tool đã chọn qua `bind_tools`.

Gate và Selector retry một lần khi output sai schema. Nếu vẫn lỗi, luồng chuyển sang hỏi lại; không fallback bind toàn bộ tool.

Selector hỗ trợ nhiều tool cho yêu cầu độc lập như vừa chỉnh điều hòa vừa phát nhạc. Tên tool bịa bị Pydantic loại trước khi đến Agent.

## Paper liên quan

[When2Call](https://arxiv.org/abs/2504.18851) cung cấp task formulation về khi nào gọi tool, hỏi lại hoặc thừa nhận tool không đáp ứng. Đây là runtime adaptation; dự án không triển khai preference optimization của paper.
