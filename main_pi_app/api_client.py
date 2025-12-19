import time
import config
import requests
import json
import os
from datetime import datetime

# ...existing code...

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
        
        print(f"[LOAD_META] Đã đọc thông tin: {checkin_data['user']} - {checkin_data['login_time']}")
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