"""
Test hiển thị video camera và tự động đóng khi phát hiện biển số
"""
# ls -l /dev/video*

import config
from lpr_processor import show_camera_and_detect_plate
import time

def test_video_lpr():
    """Test hiển thị video và phát hiện biển số"""
    print("=== TEST VIDEO LPR ===")
    print("Chương trình sẽ:")
    print("1. Hiển thị video từ camera")
    print("2. Tự động phát hiện biển số mỗi 1 giây") 
    print("3. Đóng cửa sổ khi phát hiện biển số")
    print("4. Hoặc nhấn 'q' để thoát thủ công")
    print("-" * 50)
    
    input("Nhấn ENTER để bắt đầu...")
    
    
    # Gọi function hiển thị video

    # rtsp_url = "rtsp://admin:Admin123@192.168.31.74:554/H.264"
    rtsp_url = 4  # Dùng camera mặc định của máy tính
    plate_number, time, status = show_camera_and_detect_plate(
        camera_source= rtsp_url, 
        window_name="LPR Camera - Huong vao bien so xe"
    )
    
    
    total_time = time
    
    print(f"\n=== KẾT QUẢ ===")
    print(f"⏱️  Tổng thời gian: {total_time}s")
    
    if plate_number:
        print(f"✅ Thành công phát hiện biển số: {plate_number}")
        print(f"📁 Ảnh đã lưu trong thư mục 'detected_plates/'")
    else:
        print(f"❌ Không phát hiện được biển số: {status}")

def test_multiple_attempts():
    """Test nhiều lần liên tiếp"""
    print("=== TEST NHIỀU LẦN ===")
    attempt = 1
    
    while True:
        print(f"\n--- Lần thử {attempt} ---")
        print("Nhấn ENTER để tiếp tục, hoặc 'q' để thoát...")
        
        user_input = input().strip().lower()
        if user_input == 'q':
            break
        

        # rtsp_url = "rtsp://admin:Admin123@192.168.31.74:554/H.264"
        rtsp_url = 4
        plate_number, time, status = show_camera_and_detect_plate(camera_source= rtsp_url)
        
        if plate_number:
            print(f"Lần {attempt}: Thành công - {plate_number}")
            print(f"Thời gian run model: {time}s")
        else:
            print(f"Lần {attempt}: Thất bại - {status}")
            
        attempt += 1
    
    print("Kết thúc test!")

if __name__ == "__main__":
    # Chọn chế độ test
    print("Chọn chế độ test:")
    print("1. Test 1 lần")
    print("2. Test nhiều lần")
    
    choice = input("Nhập lựa chọn (1 hoặc 2): ").strip()
    
    # Tắt Mock Mode để test thật
    config.MOCK_MODE = False
    
    if choice == "2":
        test_multiple_attempts()
    else:
        test_video_lpr()