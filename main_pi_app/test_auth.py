"""
Helper functions để xử lý authentication với backend
"""
from call_api_worker import log_entry
from call_api_worker import get_card_info
from call_api_worker import log_exit
import config
from call_api_worker import login_and_get_token

def ensure_authenticated():
    """
    Đảm bảo có JWT token hợp lệ. Nếu chưa có thì tự động login.
    """
    if config.JWT_TOKEN is None:
        print("[AUTH] Chua co JWT token, dang tu dong login...")
        
        token, user_info = login_and_get_token(
            config.API_USER_EMAIL, 
            config.API_USER_PASSWORD
        )
        
        if token:
            config.JWT_TOKEN = token
            print(f"[AUTH] Login thanh cong: {user_info['name']}")
            return True
        else:
            print("[AUTH] Login that bai!")
            return False
    
    return True

def test_authentication():
    """
    Test function để kiểm tra authentication
    """
    print("=== TEST AUTHENTICATION ===")
    
    if ensure_authenticated():
        print("✅ Authentication thành công!")
        print(f"JWT Token: {config.JWT_TOKEN[:50]}...")
        

        test_card_id = "the2"
        card_info, status = get_card_info(test_card_id)
        
        if card_info:
            print(f"✅ Test API thành công: {card_info}")

            #Test log entry
            if log_entry(test_card_id,"99A", "ABC123"):
                print("✅ Test log entry thành công!")
                print("Giả lập xe ra khỏi bãi sau 5 giây...")
                import time
                time.sleep(5)
                # == log exit
                if log_exit(test_card_id, "99A", 15000):
                    print("✅ Test log exit thành công!")
                else:
                    print("❌ Test log exit thất bại!")
            else:
                print("❌ Test log entry thất bại!")
            
            

        else:
            print(f"❌ Test API thất bại: {status}")
    else:
        print("❌ Authentication thất bại!")

    

if __name__ == "__main__":
    # Tắt mock mode để test thật
    config.MOCK_MODE = False
    test_authentication()