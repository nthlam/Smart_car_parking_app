import time
import config
import requests
import json
import os
from datetime import datetime

def login():
    """
    Đăng nhập admin và lấy JWT token
    
    Returns:
        bool: True nếu login thành công và đã set config.JWT_TOKEN, False nếu thất bại
    
    API Endpoint: POST /auth/admin/login
    Request body:
    {
        "email": "admin@example.com",
        "password": "password123"
    }
    
    Response format:
    {
        "status": "success",
        "message": "Đăng nhập admin thành công",
        "data": {
            "token": "eyJhbGciOiJIUzI1NiIs...",
            "user": {
                "user_id": "U001",
                "name": "Admin User",
                "email": "admin@example.com",
                "role": "admin"
            }
        }
    }
    """
    try:
        url = f"{config.API_BASE_URL}/auth/admin/login"
        
        headers = {
            'Content-Type': 'application/json'
        }
        
        payload = {
            'email': config.API_USER_EMAIL,
            'password': config.API_USER_PASSWORD
        }
        
        print(f"[LOGIN] Đang đăng nhập với email: {config.API_USER_EMAIL}...")
        
        response = requests.post(url, json=payload, headers=headers, timeout=config.API_TIMEOUT)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('status') == 'success':
                token = data.get('data', {}).get('token')
                user_info = data.get('data', {}).get('user', {})
                
                if token:
                    # Lưu token vào config
                    config.JWT_TOKEN = token
                    print(f"[LOGIN] ✅ Đăng nhập thành công!")
                    print(f"[LOGIN] User: {user_info.get('name')} ({user_info.get('role')})")
                    return True
                else:
                    print("[LOGIN] ❌ Không nhận được token từ server")
                    return False
            else:
                msg = data.get('message', 'Unknown error')
                print(f"[LOGIN] ❌ {msg}")
                return False
        
        elif response.status_code == 401:
            print("[LOGIN] ❌ Email hoặc mật khẩu không đúng")
            return False
        
        elif response.status_code == 403:
            print("[LOGIN] ❌ Tài khoản không có quyền admin")
            return False
        
        else:
            print(f"[LOGIN] ❌ Lỗi HTTP {response.status_code}: {response.text}")
            return False
    
    except requests.exceptions.Timeout:
        print(f"[LOGIN] ❌ Timeout sau {config.API_TIMEOUT}s")
        return False
    
    except requests.exceptions.ConnectionError:
        print("[LOGIN] ❌ Không thể kết nối tới server")
        return False
    
    except Exception as e:
        print(f"[LOGIN] ❌ Lỗi: {e}")
        return False

def save_checkin_info(card_id, plate_number, card_info):
    """
    Lưu thông tin checkin vào file .meta
    """
    try:
        checkin_data = {
            'card_id': card_id,
            'login_time': datetime.now().isoformat(),
            'plate_number': plate_number,
            'balance': card_info.get('balance', 0),
            'user': card_info.get('owner', 'Unknown'),
            'is_active': card_info.get('is_active', False),
            'status': 'checked_in'
        }
        
        # Tạo tên file dựa trên card_id
        meta_filename = f"{card_id}.meta"
        meta_path = os.path.join(config.META_FILES_DIR, meta_filename)
        
        # Tạo thư mục nếu chưa tồn tại
        os.makedirs(config.META_FILES_DIR, exist_ok=True)
        
        with open(meta_path, 'w', encoding='utf-8') as f:
            json.dump(checkin_data, f, ensure_ascii=False, indent=2)
        
        print(f"[SAVE_META] Đã lưu thông tin checkin: {meta_filename}")
        return True
        
    except Exception as e:
        print(f"[SAVE_META] Lỗi lưu file: {e}")
        return False

def load_checkin_info(card_id):
    """
    Đọc thông tin checkin từ file .meta
    """
    try:
        meta_filename = f"{card_id}.meta"
        meta_path = os.path.join(config.META_FILES_DIR, meta_filename)
        
        if not os.path.exists(meta_path):
            print(f"[LOAD_META] File không tồn tại: {meta_filename}")
            return None
        
        with open(meta_path, 'r', encoding='utf-8') as f:
            checkin_data = json.load(f)
        
        print(f"[LOAD_META] Đã đọc thông tin: {checkin_data['user']} - {checkin_data['login_time']} - {checkin_data['plate_number']}")
        return checkin_data
        
    except Exception as e:
        print(f"[LOAD_META] Lỗi đọc file: {e}")
        return None

def delete_checkin_info(card_id):
    """
    Xóa file .meta sau khi checkout thành công
    """
    try:
        meta_filename = f"{card_id}.meta"
        meta_path = os.path.join(config.META_FILES_DIR, meta_filename)
        
        if os.path.exists(meta_path):
            os.remove(meta_path)
            print(f"[DELETE_META] Đã xóa file: {meta_filename}")
            return True
        
        return False
        
    except Exception as e:
        print(f"[DELETE_META] Lỗi xóa file: {e}")
        return False

def log_entry(card_id, plate_number, card_info):
    """
    Gọi API để check-in xe vào bãi đỗ và lưu thông tin vào file .meta
    """
    try:
        # Gọi API parking check-in
        url = f"{config.API_BASE_URL}/admin/cards/{card_id}/parking/checkin"
        
        headers = {
            'Authorization': f'Bearer {config.JWT_TOKEN}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            'location': 'Main Entrance'  # Vị trí check-in
        }
        
        response = requests.post(url, json=payload, headers=headers, timeout=config.API_TIMEOUT)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('status') == 'success':
                print(f"[LOG_ENTRY] Thanh cong checkin: {card_id} - {plate_number}")
                
                # Lưu thông tin checkin vào file .meta
                if save_checkin_info(card_id, plate_number, card_info):
                    print(f"[LOG_ENTRY] Đã lưu thông tin checkin vào file .meta")
                
                return True
        
        print(f"[LOG_ENTRY] Loi checkin: {response.status_code}")
        return False
        
    except Exception as e:
        print(f"[LOG_ENTRY] Loi: {e}")
        return False

def log_exit(card_id, plate_number, fee):
    """
    Gọi API để check-out xe ra khỏi bãi đỗ và xóa file .meta
    """
    try:
        # Đọc thông tin checkin từ file .meta
        checkin_info = load_checkin_info(card_id)
        if not checkin_info:
            print(f"[LOG_EXIT] Không tìm thấy thông tin checkin cho thẻ: {card_id}")
            return False
        
        # Gọi API parking check-out
        url = f"{config.API_BASE_URL}/admin/cards/{card_id}/parking/checkout"
        
        headers = {
            'Authorization': f'Bearer {config.JWT_TOKEN}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            'location': 'Main Exit',  # Vị trí check-out
            'fee': fee,
            'checkin_time': checkin_info.get('login_time')  # Gửi thời gian checkin
        }
        
        response = requests.post(url, json=payload, headers=headers, timeout=config.API_TIMEOUT)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('status') == 'success':
                print(f"[LOG_EXIT] Thanh cong checkout: {card_id} - {plate_number}, Fee: {fee}")
                print(f"[LOG_EXIT] Thời gian đỗ: {checkin_info['login_time']} -> {datetime.now().isoformat()}")
                
                # Xóa file .meta sau khi checkout thành công
                delete_checkin_info(card_id)
                
                return True
        
        print(f"[LOG_EXIT] Loi checkout: {response.status_code}")
        return False
        
    except Exception as e:
        print(f"[LOG_EXIT] Loi: {e}")
        return False
    
def get_card_info(card_id):
    """
    Lấy thông tin thẻ từ API backend
    
    Returns:
        tuple: (card_info, status_code, message)
            - card_info (dict): Thông tin thẻ nếu thành công, None nếu lỗi
            - status_code (int): HTTP status code
            - message (str): Thông báo lỗi hoặc thành công
    
    API Endpoint: GET /admin/cards/{card_id}
    Response format:
    {
        "status": "success",
        "data": {
            "card_id": "CARD001",
            "user": {"user_id": "U001", "name": "John", "email": "..."},
            "license_plate": "51G-12345",
            "owner_name": "John Doe",
            "balance": 100000,
            "is_active": true,
            "created_at": "2025-01-01T00:00:00.000Z"
        }
    }
    """
    try:
        # Kiểm tra JWT token
        if not config.JWT_TOKEN:
            print("[GET_CARD_INFO] Chưa có JWT token, đang login...")
            if not login():
                return None, 401, "Không thể đăng nhập"
        
        url = f"{config.API_BASE_URL}/admin/cards/{card_id}"
        
        headers = {
            'Authorization': f'Bearer {config.JWT_TOKEN}',
            'Content-Type': 'application/json'
        }
        
        response = requests.get(url, headers=headers, timeout=config.API_TIMEOUT)
        
        # Xử lý response
        if response.status_code == 200:
            data = response.json()
            if data.get('status') == 'success':
                card_data = data.get('data', {})
                
                # Format lại data cho dễ sử dụng
                card_info = {
                    'card_id': card_data.get('card_id'),
                    'license_plate': card_data.get('license_plate'),
                    'owner': card_data.get('owner_name'),  # Tên chủ xe
                    'balance': card_data.get('balance', 0),
                    'is_active': card_data.get('is_active', False),
                    'user_info': card_data.get('user', {}),  # Thông tin user đầy đủ
                    'created_at': card_data.get('created_at')
                }
                
                print(f"[GET_CARD_INFO] Thành công: {card_info['owner']} - Số dư: {card_info['balance']:,} VNĐ")
                return card_info, 200, "Lấy thông tin thành công"
            else:
                msg = data.get('message', 'Unknown error')
                print(f"[GET_CARD_INFO] API trả về lỗi: {msg}")
                return None, response.status_code, msg
        
        elif response.status_code == 404:
            print(f"[GET_CARD_INFO] Không tìm thấy thẻ: {card_id}")
            return None, 404, "Thẻ không tồn tại trong hệ thống"
        
        elif response.status_code == 401:
            # Token hết hạn, thử login lại
            print("[GET_CARD_INFO] Token hết hạn, đang login lại...")
            if login():
                # Retry với token mới
                return get_card_info(card_id)
            return None, 401, "Token hết hạn và không thể đăng nhập lại"
        
        else:
            print(f"[GET_CARD_INFO] Lỗi HTTP {response.status_code}: {response.text}")
            return None, response.status_code, f"Lỗi server: {response.status_code}"
    
    except requests.exceptions.Timeout:
        print(f"[GET_CARD_INFO] Timeout khi gọi API (>{config.API_TIMEOUT}s)")
        return None, 408, "Timeout - Server không phản hồi"
    
    except requests.exceptions.ConnectionError:
        print("[GET_CARD_INFO] Không thể kết nối tới API server")
        return None, 503, "Không thể kết nối server"
    
    except Exception as e:
        print(f"[GET_CARD_INFO] Lỗi: {e}")
        return None, 500, f"Lỗi: {str(e)}"

