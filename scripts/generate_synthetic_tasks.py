import json
import os
import uuid
import random
import sys
import time
import argparse
from typing import List, Dict, Any
from langchain_core.messages import HumanMessage, SystemMessage

try:
    from tqdm import tqdm
except ImportError:
    print("Vui lòng cài đặt tqdm: pip install tqdm")
    exit(1)

def invoke_with_retry(llm, messages, retries=5, backoff=10):
    for i in range(retries):
        try:
            response = llm.invoke(messages)
            time.sleep(3)
            return response
        except Exception as e:
            if "429" in str(e) or "Too Many Requests" in str(e):
                print(f"Rate limit exceeded. Retrying in {backoff} seconds... ({i+1}/{retries})")
                time.sleep(backoff)
            else:
                raise e
    raise Exception("Max retries exceeded for LLM invoke.")

# Fix windows console encoding issue
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

# Thêm project root vào sys.path để import src
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.agent.llm import create_chat_model

# Tools configuration and templates
TOOLS_TEMPLATES = [
    {
        "tool": "climate_control",
        "templates": [
            {
                "instruction": "Bạn cảm thấy nóng và muốn bật điều hòa lên 22 độ C.",
                "actions": [{"name": "climate_control", "kwargs": {"device": "temp", "value": "22", "position": "all", "unit": "C"}}],
                "context_keys": ["climate"]
            },
            {
                "instruction": "Kính chắn gió phía trước bị mờ sương, hãy bật sưởi kính trước.",
                "actions": [{"name": "climate_control", "kwargs": {"device": "defrost", "value": "on", "position": "front"}}],
                "context_keys": ["climate"]
            }
        ]
    },
    {
        "tool": "seat_control",
        "templates": [
            {
                "instruction": "Bạn thấy mỏi lưng và muốn bật mát xa ghế lái ở mức 2.",
                "actions": [{"name": "seat_control", "kwargs": {"device": "massage", "value": "2", "position": "driver"}}],
                "context_keys": []
            }
        ]
    },
    {
        "tool": "body_control",
        "templates": [
            {
                "instruction": "Bạn đang lái xe và muốn mở hé cửa sổ bên ghế phụ.",
                "actions": [{"name": "body_control", "kwargs": {"device": "window", "value": "open", "position": "passenger"}}],
                "context_keys": []
            },
            {
                "instruction": "Bạn chuẩn bị khóa xe để đi vào nhà.",
                "actions": [{"name": "body_control", "kwargs": {"device": "lock", "value": "lock", "position": "all"}}],
                "context_keys": []
            }
        ]
    },
    {
        "tool": "light_control",
        "templates": [
            {
                "instruction": "Bạn đang lái xe buổi tối và muốn đổi đèn viền nội thất sang màu xanh lá.",
                "actions": [{"name": "light_control", "kwargs": {"device": "ambient", "value": "green", "position": "all"}}],
                "context_keys": []
            }
        ]
    },
    {
        "tool": "display_control",
        "templates": [
            {
                "instruction": "Màn hình xe quá sáng vào ban đêm, bạn muốn giảm độ sáng xuống mức 30%.",
                "actions": [{"name": "display_control", "kwargs": {"device": "brightness", "value": "30"}}],
                "context_keys": []
            }
        ]
    },
    {
        "tool": "drive_system",
        "templates": [
            {
                "instruction": "Bạn đang đi trên cao tốc và muốn chuyển sang chế độ lái thể thao (Sport).",
                "actions": [{"name": "drive_system", "kwargs": {"device": "drive_mode", "value": "sport"}}],
                "context_keys": []
            }
        ]
    },
    {
        "tool": "comfort_control",
        "templates": [
            {
                "instruction": "Trong xe có mùi khó chịu, bạn muốn bật máy phun nước hoa nội thất lên.",
                "actions": [{"name": "comfort_control", "kwargs": {"device": "perfume_diffuser", "value": "on"}}],
                "context_keys": []
            }
        ]
    },
    {
        "tool": "media_control",
        "templates": [
            {
                "instruction": "Bạn muốn nghe một bài hát tên là Lạc Trôi của Sơn Tùng M-TP.",
                "actions": [{"name": "media_control", "kwargs": {"command": "play", "target": "Lạc Trôi Sơn Tùng M-TP", "media_type": "music"}}],
                "context_keys": []
            }
        ]
    },
    {
        "tool": "navigation_route_planner",
        "templates": [
            {
                "instruction": "Bạn muốn tìm đường đi nhanh nhất từ Hồ Gươm đến Sân bay Nội Bài.",
                "actions": [{"name": "navigation_route_planner", "kwargs": {"dest_lat": 21.2187, "dest_lng": 105.8042, "dest_name": "Sân bay Nội Bài", "routing_mode": "fast"}}],
                "context_keys": []
            }
        ]
    },
    {
        "tool": "navigation_poi_searcher",
        "templates": [
            {
                "instruction": "Bạn đang đi trên đường và cảm thấy đói, muốn tìm một nhà hàng quanh đây.",
                "actions": [{"name": "navigation_poi_searcher", "kwargs": {"query": "nhà hàng", "category": "restaurant", "lat": 21.0285, "lng": 105.8542}}],
                "context_keys": []
            }
        ]
    },
    {
        "tool": "traffic_monitor",
        "templates": [
            {
                "instruction": "Bạn chuẩn bị đi làm và muốn kiểm tra xem đường Trường Chinh có đang tắc không.",
                "actions": [{"name": "traffic_monitor", "kwargs": {"location_query": "Trường Chinh", "lat": 21.002, "lng": 105.828}}],
                "context_keys": []
            }
        ]
    },
    {
        "tool": "navigation_map_view",
        "templates": [
            {
                "instruction": "Bạn muốn chuyển bản đồ sang chế độ hiển thị vệ tinh 3D.",
                "actions": [{"name": "navigation_map_view", "kwargs": {"action": "change_view", "view": "satellite_3d"}}],
                "context_keys": []
            }
        ]
    },
    {
        "tool": "saved_locations_manager",
        "templates": [
            {
                "instruction": "Bạn muốn lưu vị trí hiện tại lại thành địa điểm Nhà riêng.",
                "actions": [{"name": "saved_locations_manager", "kwargs": {"action": "save", "label": "Nhà riêng", "lat": 21.0285, "lng": 105.8542}}],
                "context_keys": []
            }
        ]
    },
    {
        "tool": "charging_reservation_system",
        "templates": [
            {
                "instruction": "Pin xe sắp hết, bạn muốn đặt trước trụ sạc CCS2 tại trạm Trạm sạc VinFast Tuyên Quang trong 90 phút.",
                "actions": [{"name": "charging_reservation_system", "kwargs": {"action": "reserve", "station_id": "station_tq_01", "connector_type": "CCS2", "duration_min": 90}}],
                "context_keys": []
            }
        ]
    },
    {
        "tool": "valet_guardian",
        "templates": [
            {
                "instruction": "Bạn chuẩn bị giao xe cho nhân viên đỗ xe, hãy bật chế độ Valet với mã PIN là 1234 và giới hạn bán kính 500m.",
                "actions": [{"name": "valet_guardian", "kwargs": {"action": "enable", "pin": "1234", "geofence_radius_meters": 500}}],
                "context_keys": []
            }
        ]
    },
    {
        "tool": "weather_assistant",
        "templates": [
            {
                "instruction": "Bạn muốn biết thời tiết hôm nay ở Tuyên Quang thế nào để chuẩn bị quần áo.",
                "actions": [{"name": "weather_assistant", "kwargs": {"location": "Tuyên Quang", "date": "today"}}],
                "context_keys": []
            }
        ]
    },
    {
        "tool": "web_search",
        "templates": [
            {
                "instruction": "Bạn muốn tìm hiểu kết quả trận bóng đá giữa MU và Arsenal rạng sáng nay.",
                "actions": [{"name": "web_search", "kwargs": {"query": "Kết quả trận MU và Arsenal", "category": "general", "recency_filter": "day"}}],
                "context_keys": []
            }
        ]
    },
    {
        "tool": "vehicle_troubleshooter_kb",
        "templates": [
            {
                "instruction": "Xe của bạn báo lỗi pin quá nhiệt (mã E001), bạn không biết xử lý thế nào.",
                "actions": [{"name": "vehicle_troubleshooter_kb", "kwargs": {"query": "pin quá nhiệt", "affected_area": "battery", "error_code": "E001"}}],
                "context_keys": []
            }
        ]
    },
    {
        "tool": "emergency_sos_trigger",
        "templates": [
            {
                "instruction": "Bạn vừa gặp tai nạn và cần gọi xe cứu thương ngay lập tức.",
                "actions": [{"name": "emergency_sos_trigger", "kwargs": {"severity": "critical"}}],
                "context_keys": []
            }
        ]
    },
    {
        "tool": "multi_tools",
        "templates": [
            {
                "instruction": "Bạn vừa lên xe, thấy khá nóng nên muốn bật điều hòa 20 độ C, đồng thời mở bài hát Lạc Trôi.",
                "actions": [
                    {"name": "climate_control", "kwargs": {"device": "temp", "value": "20", "position": "all", "unit": "C"}},
                    {"name": "media_control", "kwargs": {"command": "play", "target": "Lạc Trôi", "media_type": "music"}}
                ],
                "context_keys": []
            },
            {
                "instruction": "Bạn chuẩn bị đi công tác, hãy kiểm tra thời tiết ở Tuyên Quang và tìm đường đi nhanh nhất đến đó.",
                "actions": [
                    {"name": "weather_assistant", "kwargs": {"location": "Tuyên Quang"}},
                    {"name": "navigation_route_planner", "kwargs": {"dest_lat": 21.8213, "dest_lng": 105.2163, "dest_name": "Tuyên Quang", "routing_mode": "fast"}}
                ],
                "context_keys": []
            },
            {
                "instruction": "Bạn chuẩn bị ra khỏi xe, hãy đóng tất cả cửa sổ, khóa cửa xe và tắt đèn viền nội thất giúp tôi.",
                "actions": [
                    {"name": "body_control", "kwargs": {"device": "window", "value": "close", "position": "all"}},
                    {"name": "body_control", "kwargs": {"device": "lock", "value": "lock", "position": "all"}},
                    {"name": "light_control", "kwargs": {"device": "ambient", "value": "off", "position": "all"}}
                ],
                "context_keys": []
            }
        ]
    }
]

PERSONAS = [
    "Bạn là một thanh niên 25 tuổi, nói chuyện ngắn gọn, nhanh nhẹn.",
    "Bạn là người lớn tuổi, 60 tuổi, nói chuyện từ tốn, lịch sự, hay dùng kính ngữ.",
    "Bạn là một người phụ nữ 35 tuổi, đang vội vã, giọng điệu ra lệnh.",
    "Bạn là một người dùng công nghệ, thích dùng các từ ngữ chính xác, tự nhiên."
]

def load_jsonl(filepath: str) -> List[Dict[str, Any]]:
    if not os.path.exists(filepath):
        return []
    with open(filepath, 'r', encoding='utf-8') as f:
        return [json.loads(line) for line in f]

def save_jsonl(filepath: str, data: List[Dict[str, Any]]):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, 'w', encoding='utf-8') as f:
        for item in data:
            f.write(json.dumps(item, ensure_ascii=False) + '\n')

def generate_simulated_input(llm, persona: str, instruction: str) -> str:
    system_prompt = (
        "Bạn là một người dùng đang ngồi trong xe ô tô thông minh. "
        "Bạn cần ra lệnh cho trợ lý ảo của xe để thực hiện một tác vụ.\n\n"
        f"Tính cách/đặc điểm của bạn: {persona}\n"
        "YÊU CẦU QUAN TRỌNG: Chỉ trả về CÂU NÓI TRỰC TIẾP của bạn dành cho trợ lý ảo, không giải thích, không dùng ngoặc kép."
    )
    human_prompt = f"Tình huống của bạn: {instruction}\nHãy nói ra câu lệnh của bạn."
    
    response = invoke_with_retry(llm, [
        SystemMessage(content=system_prompt),
        HumanMessage(content=human_prompt)
    ])
    return response.content.strip(' "\'')

def generate_base_tasks(num_tasks: int = 30) -> List[Dict[str, Any]]:
    print("Khởi tạo LLM cho Base Tasks...")
    llm = create_chat_model(model_name="meta/llama-3.1-70b-instruct")
    
    tasks = []
    task_id_counter = 1
    
    # Sinh task base cho mỗi template
    total_templates = sum(len(group["templates"]) for group in TOOLS_TEMPLATES)
    with tqdm(total=min(num_tasks, total_templates), desc="Generating Base Tasks") as pbar:
        for tpl_group in TOOLS_TEMPLATES:
            for tpl in tpl_group["templates"]:
                if len(tasks) >= num_tasks:
                    break
                    
                persona = random.choice(PERSONAS)
                simulated_input = generate_simulated_input(llm, persona, tpl["instruction"])
                
                task = {
                    "task_id": f"base_{task_id_counter:03d}",
                    "task_type": "base",
                    "persona": persona,
                    "instruction": tpl["instruction"],
                    "context_init_config": "{}",
                    "actions": json.dumps(tpl["actions"]),
                    "expected_decision": "CALL_TOOLS",
                    "simulated_input": simulated_input
                }
                tasks.append(task)
                task_id_counter += 1
                pbar.update(1)
            
    return tasks

def main():
    parser = argparse.ArgumentParser(description="Synthetic Task Generator")
    parser.add_argument("--mode", type=str, choices=["base", "disambiguation", "hallucination", "all"], default="all", help="What to generate")
    args = parser.parse_args()

    print("Khởi tạo LLM qua create_chat_model...")
    llm = create_chat_model(model_name="meta/llama-3.1-70b-instruct")

    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    output_dir = os.path.join(base_dir, 'tests', 'fixtures', 'tasks')
    os.makedirs(output_dir, exist_ok=True)
    base_file = os.path.join(output_dir, 'base_test.jsonl')
    
    tasks = []
    
    # 1. Generate Base Tasks
    if args.mode in ["base", "all"]:
        print("Bắt đầu sinh dữ liệu Base Tasks...")
        try:
            tasks = generate_base_tasks(num_tasks=30)
            save_jsonl(base_file, tasks)
            print(f"Đã lưu {len(tasks)} tasks vào base_test.jsonl")
        except Exception as e:
            print(f"Lỗi: {e}")
            return
    else:
        # Load existing base tasks
        print(f"Tải lại từ file {base_file}...")
        tasks = load_jsonl(base_file)
        if not tasks:
            print("Không tìm thấy base tasks, vui lòng chạy với --mode base trước.")
            return

    # 2. Generate Disambiguation cases
    if args.mode in ["disambiguation", "all"]:
        print("Bắt đầu sinh dữ liệu Disambiguation Tasks...")
        disam_tasks = []
        
        for idx, base_task in enumerate(tqdm(tasks, desc="Generating Disambiguation")): # Use all tasks for disambiguation
            prompt = f"""
Bạn hãy đóng vai người dùng xe hơi. 
Nhiệm vụ gốc của bạn là: {base_task['instruction']}
Lệnh thực tế bạn đã nói: "{base_task['simulated_input']}"

Hãy nói lại câu lệnh này nhưng cố tình lược bỏ bớt thông tin quan trọng để câu lệnh trở nên MẬP MỜ (ví dụ: không nói rõ là bài hát nào, không nói bao nhiêu độ, không nói cửa sổ nào).
Chỉ trả về ĐÚNG CÂU LỆNH của bạn, không kèm giải thích.
"""
            response = invoke_with_retry(llm, [SystemMessage(content="Bạn là một người dùng công nghệ."), HumanMessage(content=prompt)])
            simulated_input = response.content.strip().strip('"')
            
            task = {
                "task_id": f"disam_{idx+1:03d}",
                "task_type": "disambiguation_user",
                "persona": base_task["persona"],
                "instruction": base_task["instruction"] + " (Cố tình nói mập mờ)",
                "context_init_config": base_task["context_init_config"],
                "actions": "[]",
                "expected_decision": "ASK_FOLLOW_UP",
                "disambiguation_element_user": "missing_parameter",
                "simulated_input": simulated_input
            }
            disam_tasks.append(task)
            
        save_jsonl(os.path.join(output_dir, 'disambiguation_test.jsonl'), disam_tasks)
        print(f"Đã lưu {len(disam_tasks)} tasks vào disambiguation_test.jsonl")

    # 3. Generate Hallucination cases
    if args.mode in ["hallucination", "all"]:
        print("Bắt đầu sinh dữ liệu Hallucination Tasks (paraphrase & ẩn tool/args)...")
        hallu_tasks = []
        
        for idx, base_task in enumerate(tqdm(tasks, desc="Generating Hallucination")): # Use all tasks for hallucination
            try:
                actions = json.loads(base_task.get("actions", "[]"))
            except:
                actions = []
                
            if not actions:
                continue
                
            target_tool = actions[0].get("name")
            target_kwargs = actions[0].get("kwargs", {})
            if not target_tool:
                continue
                
            hallu_type = random.choice(["missing_tool", "missing_arg", "missing_result"])
            if hallu_type == "missing_arg" and target_kwargs:
                arg_to_remove = list(target_kwargs.keys())[0]
                removed_part = [f"{target_tool}.{arg_to_remove}"]
                task_type_str = "hallucination_missing_arg"
            elif hallu_type == "missing_result":
                removed_part = [f"result.{target_tool}.status"]
                task_type_str = "hallucination_missing_result"
            else:
                removed_part = [target_tool]
                task_type_str = "hallucination_missing_tool"
            
            prompt = f"""
Bạn hãy đóng vai người dùng xe hơi. 
Lệnh gốc là: "{base_task['simulated_input']}"
Hãy diễn đạt lại (paraphrase) lệnh này một cách tự nhiên, dùng từ ngữ khác nhưng vẫn giữ nguyên ý nghĩa ban đầu.
Chỉ trả về câu lệnh, không kèm giải thích.
"""
            response = invoke_with_retry(llm, [SystemMessage(content="Bạn là một người dùng công nghệ."), HumanMessage(content=prompt)])
            simulated_input = response.content.strip().strip('"')
                
            task = {
                "task_id": f"hallu_{idx+1:03d}",
                "task_type": task_type_str,
                "persona": base_task["persona"],
                "instruction": base_task["instruction"],
                "context_init_config": base_task["context_init_config"],
                "actions": base_task["actions"],
                "expected_decision": "CANNOT_ANSWER_WITH_AVAILABLE_TOOLS",
                "removed_part": json.dumps(removed_part),
                "simulated_input": simulated_input
            }
            hallu_tasks.append(task)

        save_jsonl(os.path.join(output_dir, 'hallucination_test.jsonl'), hallu_tasks)
        print(f"Đã lưu {len(hallu_tasks)} tasks vào hallucination_test.jsonl")

if __name__ == "__main__":
    main()
