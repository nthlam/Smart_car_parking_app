import threading
import time
import config
from hardware_manager import HardwareManager
import api_client
import lpr_processor

# === Các hàm chạy trong Thread ===

def api_thread_worker(card_id, results_dict):
    """
    Luồng 1: Chỉ làm việc gọi API check thẻ.
    """
    print(f"[Thread-API] Bat dau: Kiem tra the {card_id}")
    info, status, msg = api_client.get_card_info(card_id)
    if info:
        results_dict['info'] = info
        print(f"[Thread-API] Nhan duoc thong tin: {info}")
    else:
        results_dict['error_msg'] = msg # Ghi lỗi vào
        results_dict['status'] = status
    print(f"[Thread-API] Ket thuc.")

def lpr_thread_worker(results_dict):
    """
    Luồng 2: Chỉ làm việc chụp ảnh và gọi API LPR.
    """
    print(f"[Thread-LPR] Bat dau: Nhan dien bien so...")
    plate, time, status = lpr_processor.show_camera_and_detect_plate()
    if plate:
        results_dict['plate_number'] = plate
    else:
        # Nếu đã có lỗi từ API, không ghi đè
        if 'error_msg' not in results_dict:
             results_dict['error_msg'] = status
    print(f"[Thread-LPR] Ket thuc.")

# === Vòng lặp chính của ứng dụng ===

def main_loop():
    """Hàm chạy chính, điều phối mọi hoạt động."""
    hw = HardwareManager()
    
    try:
        while True:
            # --- Bước 1: Chờ sự kiện (Blocking) ---
            # Luồng chính sẽ "ngủ" ở đây cho đến khi có thẻ quẹt
            card_id = hw.wait_for_rfid_card()
            time.sleep(1)
            if not card_id:
                continue # Nếu đọc thẻ lỗi, chờ thẻ tiếp theo
            
            print(f"[Main] Nhan dien the: {card_id}")
            
            # Dict để thu thập kết quả từ các luồng
            results = {}

            # --- Bước 2: Tạo và Khởi chạy 2 luồng song song ---
            api_thread = threading.Thread(target=api_thread_worker, args=(card_id, results))
            lpr_thread = threading.Thread(target=lpr_thread_worker, args=(results,))
            
            start_time = time.time()
            api_thread.start()
            lpr_thread.start()
            
            # --- Bước 3: Chờ (Join) 2 luồng hoàn thành ---
            # Xác định thời gian timeout tổng
            # Lấy giá trị lớn hơn giữa 2 timeout
            max_timeout = max(config.API_TIMEOUT, config.LPR_API_TIMEOUT) + 1.0 # Thêm 1s dự phòng
            
            api_thread.join()
            lpr_thread.join()
            
            print(f"[Main] Hoan thanh 2 luong trong {time.time() - start_time:.2f} giay")

            # --- Bước 4: Xử lý kết quả ---
            
            # 4.1. Kiểm tra lỗi (Lỗi API, Lỗi LPR, Lỗi Timeout)
            if 'error_msg' in results:
                print(f"[Main-ERROR] Loi: {results['error_msg']}")
                # TODO: Hiển thị lỗi này ra màn hình/loa
                continue # Quay lại vòng lặp chờ thẻ
            
            if api_thread.is_alive() or lpr_thread.is_alive():
                print(f"[Main-ERROR] Loi: Timeout (API hoac LPR qua han)")
                continue

            if 'info' not in results or 'plate_number' not in results:
                if 'info' not in results:
                    print(f"[Main-ERROR] Loi: Khong nhan duoc thong tin card tu API")
                if 'plate_number' not in results:
                    print(f"[Main-ERROR] Loi: Khong nhan duoc bien so tu LPR")
                else: print(f"[Main-ERROR] ",results['plate_number'])

                continue
                
            # --- Bước 5: Logaic nghiệp vụ (Nếu không có lỗi) ---
            info = results['info']
            plate_number = results['plate_number']
            
            print(f"[Main] KET QUA:")
            print(f"  - Chu a: {info.get('owner', 'N/A')}")
            print(f"  - So du: {info.get('balance', 0)}")
            print(f"  - Bien so: {plate_number}")

            # 5.1. Kiểm tra tiền
            if info.get('balance', 0) >= config.BALANCE_THRESHOLD:
                print(f"[Main-SUCCESS] So du du. Dang mo barrier...")
                # TODO: Hiển thị "Mời vào" ra màn hình
                
                # Gửi log lên server (có thể chạy thread riêng nếu muốn nhanh hơn)
                api_client.log_entry(card_id, plate_number)
                
                # Mở barrier
                hw.control_barrier("open")
                print(f"[Main] GIAO DICH HOAN TAT.")
                
            else:
                # 5.2. Không đủ tiền
                print(f"[Main-FAILED] Khong du tien. Yeu cau nap them.")
                # TODO: Hiển thị "Không đủ tiền" ra màn hình
                # Không làm gì cả, không mở barrier

    except KeyboardInterrupt:
        print("\n[Main] Nhan Ctrl+C, thoat chuong trinh...")
    finally:
        # Bước cuối: Dọn dẹp
        hw.cleanup()
        print("[Main] Da don dep. Thoat.")

if __name__ == "__main__":
    main_loop()