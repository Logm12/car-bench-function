# Tuần 2: Pydantic schema và metadata

Mỗi tool built-in có một Pydantic model trong `src/tools/models.py`. Registry dùng model để sinh OpenAI-compatible JSON Schema và lưu metadata:

- `read_only`: tool có thay đổi trạng thái hay không.
- `concurrency_key`: các tool cùng key phải chạy tuần tự.
- `confirmation_policy`: điều kiện theo arguments để kích hoạt HITL.

## Conditional validation

- Charging `check_status`, `reserve`, `cancel` cần `station_id`.
- Valet `activate`, `deactivate` cần PIN bốn chữ số; `status` không cần PIN.
- Saved location `save` cần label và address hoặc tọa độ.
- Map `set_view`/`set_theme` cần giá trị tương ứng.
- Vehicle temperature, fan và seat level có giới hạn an toàn.

Tham số ngoài schema bị từ chối. Catalog đầy đủ nằm tại [tools_schema_ref.md](../tools_schema_ref.md).
