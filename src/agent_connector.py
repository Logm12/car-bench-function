import re
from typing import Dict, Any, Tuple
from src.registry import registry
from src.executor import executor

# Load tools registration by importing the package
import src.tools

class AgentConnector:
    def __init__(self):
        self.registry = registry
        self.executor = executor

    def parse_natural_language(self, query: str) -> Tuple[str, Dict[str, Any]]:
        """
        Simulates an LLM parsing natural language into a structured Tool Call.
        In a real app, this would query OpenAI or Gemini API.
        """
        q = query.lower()
        
        # 1. Route planning requests
        if "đường" in q or "route" in q or "dẫn đường" in q:
            if "retry" in q or "thử lại" in q:
                return "navigation_route_planner", {"dest_lat": 0.0, "dest_lng": 0.0, "dest_name": "RetryTest", "routing_mode": "fast"}
            
            # Extract destination name if any
            dest_name = "Địa điểm yêu cầu"
            match = re.search(r"(?:đến|đi)\s+([^,]+?)(?:\s+tránh|$)", query, re.IGNORECASE)
            if match:
                dest_name = match.group(1).strip()
                
            avoid_val = ""
            if "tránh" in q:
                if "thu phí" in q or "trạm thu phí" in q:
                    avoid_val = "toll"
                elif "cao tốc" in q:
                    avoid_val = "highway"
                    
            return "navigation_route_planner", {
                "dest_lat": 21.0285, 
                "dest_lng": 105.8542, 
                "dest_name": dest_name, 
                "avoid": avoid_val,
                "routing_mode": "fast"
            }
            
        # 2. Charging reservation requests
        elif "sạc" in q or "charging" in q or "đặt chỗ sạc" in q:
            action = "search"
            if "đặt" in q or "reserve" in q or "book" in q:
                action = "reserve"
            elif "kiểm tra" in q or "check" in q:
                action = "check_status"
                
            station = "station-045"
            if "landmark" in q:
                station = "station-045"
            elif "hanoi" in q:
                station = "station-109"
                
            connector = "CCS2"
            if "chahemo" in q or "chademo" in q:
                connector = "CHAdeMO"
            elif "type2" in q:
                connector = "Type2"
                
            duration = 60
            match = re.search(r"(\d+)\s*phút", q)
            if match:
                duration = int(match.group(1))
                
            return "charging_reservation_system", {
                "action": action,
                "station_id": station,
                "connector_type": connector,
                "duration_min": duration,
                "reservation_time": "now"
            }
            
        # 3. Smart home control requests
        elif "nhà" in q or "garage" in q or "cửa cuốn" in q or "smart home" in q:
            device = "garage_door"
            action = "open"
            
            if "đóng" in q or "khóa" in q or "close" in q:
                action = "close"
            elif "điều hòa" in q or "ac" in q:
                device = "home_ac"
                action = "turn_on"
                if "tắt" in q:
                    action = "turn_off"
            elif "đèn" in q or "light" in q:
                device = "home_light"
                action = "turn_on"
                if "tắt" in q:
                    action = "turn_off"
                    
            value = None
            # Extract temp if in request
            match = re.search(r"(\d+)\s*độ", q)
            if match:
                value = match.group(1)
                action = "set_value"
                
            return "smart_home_gateway", {
                "device": device,
                "action": action,
                "value": value
            }
            
        # 4. Vehicle control requests
        elif "điều hòa" in q or "quạt" in q or "nhiệt độ" in q or "sấy ghế" in q or "sưởi ghế" in q:
            system = "climate"
            device = "temp"
            value = "22"
            
            if "sấy ghế" in q or "sưởi ghế" in q or "sấy" in q:
                system = "seat"
                device = "seat_heat"
                # Extract level
                match = re.search(r"mức\s*(\d+)", q)
                if match:
                    value = match.group(1)
                else:
                    value = "2"
            elif "quạt" in q:
                device = "fan"
                match = re.search(r"mức\s*(\d+)", q)
                if match:
                    value = match.group(1)
                else:
                    value = "3"
            elif "độ" in q:
                device = "temp"
                match = re.search(r"(\d+)\s*độ", q)
                if match:
                    value = match.group(1)
                    
            return "vehicle_control", {
                "system": system,
                "device": device,
                "value": value,
                "position": "all"
            }
            
        # 5. Valet mode requests
        elif "gửi xe" in q or "valet" in q:
            action = "activate"
            if "hủy" in q or "tắt" in q:
                action = "deactivate"
                
            pin = "1234"
            match = re.search(r"pin\s*(\d+)", q)
            if match:
                pin = match.group(1)
                
            speed = 50
            match = re.search(r"tốc độ\s*(\d+)", q)
            if match:
                speed = int(match.group(1))
                
            return "valet_guardian", {
                "action": action,
                "pin": pin,
                "speed_limit_kph": speed
            }
            
        # 6. SOS emergency requests
        elif "sos" in q or "khẩn cấp" in q or "tai nạn" in q:
            severity = "critical"
            if "nhẹ" in q:
                severity = "low"
            return "emergency_sos_trigger", {
                "severity": severity,
                "share_medical_info": True
            }
            
        # Default or unrecognized
        return "unrecognized_command", {}

    def handle_user_request(self, user_query: str) -> str:
        """
        Main interface executing parsing, validation, execution, and verbal feedback.
        """
        print(f"\n[USER COMMAND]: \"{user_query}\"")
        
        # Phase 1: Parsing/Extraction
        tool_name, args = self.parse_natural_language(user_query)
        
        if tool_name == "unrecognized_command":
            return "Dạ, em chưa hiểu câu hỏi của anh chị. Anh chị nói rõ hơn giúp em được không ạ?"
            
        print(f"[LLM Agent Extraction]: Tool='{tool_name}' | Arguments={args}")
        
        # Phase 2: Execution via Function Calling Module
        result = self.executor.execute(tool_name, args)
        
        # Phase 3: Post-processing to Natural Response
        if result["status"] == "success":
            data = result["data"]
            # Generate a nice conversational response in Vietnamese
            if tool_name == "navigation_route_planner":
                return f"Dạ, em đã lập lộ trình đi tới {data['destination']}. Khoảng cách khoảng {data['distance_km']} km, dự kiến di chuyển hết {data['duration_min']} phút. Chúc anh/chị lái xe an toàn!"
            elif tool_name == "charging_reservation_system":
                if args["action"] == "reserve":
                    return f"Dạ, em đã đặt chỗ thành công cổng sạc {data['connector_type']} tại trạm sạc {data['station_id']}. Vị trí sạc của anh/chị là Slot #{data['slot_number']}. Ước tính chi phí sạc là {data['estimated_cost']}."
                else:
                    return f"Dạ, thông tin trạng thái sạc: {data['message']}"
            elif tool_name == "smart_home_gateway":
                return f"Dạ, em đã gửi lệnh điều khiển nhà thông minh. {data['message']}"
            elif tool_name == "vehicle_control":
                return f"Dạ, em đã thiết lập {data['system']} cho xe rồi ạ. {data['message']}"
            elif tool_name == "valet_guardian":
                return f"Dạ, đã thiết lập chế độ gửi xe: {data['message']}"
            elif tool_name == "emergency_sos_trigger":
                return f"⚠️ [SOS CẢNH BÁO] Hệ thống đã phát tín hiệu cứu hộ khẩn cấp tới dịch vụ y tế và người thân kèm theo định vị tọa độ của xe. Giữ bình tĩnh, nhân viên cứu hộ đang kết nối điện thoại với anh/chị."
            return f"Dạ, em đã thực thi thành công công cụ '{tool_name}': {data.get('message', 'Đã xong')}"
        else:
            # Format friendly error responses
            err_code = result.get("error_code")
            msg = result.get("message")
            if err_code == "INVALID_ARGUMENTS":
                return f"Dạ, em không thể thực hiện do tham số truyền vào không hợp lệ: {msg}. Anh/chị kiểm tra lại thông tin giúp em nhé."
            elif err_code == "EXECUTION_TIMEOUT":
                return f"Dạ, kết nối tới hệ thống đang tạm thời gián đoạn sau vài lần thử lại. Anh/chị vui lòng thử lại sau ít phút hoặc thao tác trực tiếp trên màn hình."
            return f"Dạ, có lỗi xảy ra khi thực hiện lệnh: {msg}"
