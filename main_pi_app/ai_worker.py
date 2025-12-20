import time
import config
import cv2
import requests
import base64
import os
import re
from datetime import datetime

def clean_plate_text(plate_text):
    """
    Làm sạch text biển số, chỉ giữ lại chữ cái và số.
    Loại bỏ các ký tự đặc biệt, khoảng trắng, dấu câu, dấu gạch ngang.
    
    Args:
        plate_text: Text gốc từ OCR
        
    Returns:
        str: Text đã được làm sạch (chỉ chứa 0-9, a-z, A-Z)
    """
    if not plate_text:
        return ""
    
    # Chỉ giữ lại chữ cái (a-z, A-Z) và số (0-9)
    # Loại bỏ tất cả ký tự khác bao gồm dấu gạch ngang
    cleaned = re.sub(r'[^a-zA-Z0-9]', '', plate_text)
    
    print(f"[CLEAN] Gốc: '{plate_text}' → Sau khi làm sạch: '{cleaned}'")
    return cleaned

def detect(frame, save_detected_plate=False):
    """
    Phát hiện biển số từ frame có sẵn (không mở camera).
    Dùng cho PyQt GUI khi đã có frame từ CameraThread.
    
    Args:
        frame: OpenCV frame (numpy array) đã có sẵn
        save_detected_plate: True = lưu ảnh biển số vào file
        
    Returns:
        tuple: (plate_number, processing_time, status)
            - plate_number: Biển số phát hiện được (hoặc None)
            - processing_time: Thời gian xử lý (giây)
            - status: Trạng thái ("Success" hoặc lỗi)
    """
    if config.MOCK_MODE:
        print("[DETECT_MOCK] Chế độ giả lập")
        time.sleep(0.5)  # Giả lập thời gian xử lý
        return "51G-MOCK.99", 0.5, "Success"
    
    try:
        if frame is None:
            return None, 0, "Lỗi: Frame rỗng"
        
        print("[DETECT] Đang xử lý frame...")
        start_time = time.time()
        
        # Encode frame thành base64
        success, buffer = cv2.imencode('.jpg', frame)
        if not success:
            return None, 0, "Lỗi: Không thể encode frame"
        
        base64_image = base64.b64encode(buffer).decode('utf-8')
        
        # Gửi đến AI Server
        payload = {'image': base64_image}
        response = requests.post(config.LPR_API_URL, json=payload, timeout=config.LPR_API_TIMEOUT)
        
        if response.status_code == 200:
            data = response.json()
            result = data.get('message', '')
            
            end_time = time.time()
            processing_time = round(end_time - start_time, 2)
            
            if result and result != "No plate detected":
                # Làm sạch text biển số
                cleaned_result = clean_plate_text(result)
                
                if not cleaned_result:
                    print("[DETECT] Text sau khi làm sạch rỗng")
                    return None, processing_time, "Invalid plate text"
                
                print(f"[DETECT] ✅ Phát hiện: {cleaned_result} (Thời gian: {processing_time}s)")
                
                # Lưu ảnh nếu được yêu cầu
                if save_detected_plate:
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    os.makedirs("detected_plates", exist_ok=True)
                    image_path = f"detected_plates/{timestamp}_{cleaned_result}.jpg"
                    cv2.imwrite(image_path, frame)
                    print(f"[DETECT] Đã lưu: {image_path}")
                
                return cleaned_result, processing_time, "Success"
            else:
                print("[DETECT] Chưa phát hiện biển số rõ ràng")
                return None, processing_time, "No plate detected"
        else:
            return None, 0, f"Lỗi API: {response.status_code}"
            
    except requests.exceptions.Timeout:
        print(f"[DETECT] Timeout sau {config.LPR_API_TIMEOUT}s")
        return None, 0, "Timeout"
    except Exception as e:
        print(f"[DETECT] Lỗi: {e}")
        return None, 0, f"Lỗi: {str(e)}"

def get_plate_number(camera_source=2, save_detected_plate=False):
    """
    Luồng 2 (Thread 2): Chụp ảnh, gửi đến AI Server và nhận diện biển số.
    
    Args:
        camera_source: Nguồn camera (0 = camera mặc định)
        save_detected_plate: True = lưu ảnh biển số vào file
    """
    # ...existing code...
    
def show_camera_and_detect_plate(camera_source, window_name="Camera - Press 'q' to quit"):
    """
    Hiển thị video từ camera và tự động đóng khi phát hiện biển số.
    
    Args:
        camera_source: Nguồn camera (0 = camera mặc định)
        window_name: Tên cửa sổ hiển thị
        
    Returns:
        plate_number: Biển số được phát hiện (hoặc None)
        status: Trạng thái ("Success" hoặc lỗi)
    """
    
    if config.MOCK_MODE:
        print("[VIDEO_MOCK] Chế độ giả lập - không hiển thị camera")
        print("Nhấn ENTER để giả lập phát hiện biển số...")
        input()
        return "51G-MOCK.88", "Success"
    
    cap = None
    try:
        print(f"[VIDEO] Đang mở camera {camera_source}...")
        cap = cv2.VideoCapture(camera_source)
        
        if not cap.isOpened():
            return None, "Lỗi: Không thể mở camera"
        
        # Cấu hình camera
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 10)
        
        print(f"[VIDEO] Camera đã mở. Hiển thị cửa sổ '{window_name}'")
        
        frame_count = 0
        detection_interval = 10  # Gửi API mỗi 30 frame (1 giây nếu 30fps)
        
        cv2.namedWindow(window_name, cv2.WINDOW_NORMAL) # Cho phép thay đổi kích thước cửa sổ
        cv2.resizeWindow(window_name, 800, 600)
        while True:
            ret, frame = cap.read()
            if not ret:
                return None, "Lỗi: Không thể đọc frame từ camera"
            # Thêm text hướng dẫn lên video
            cv2.putText(frame, f"Frame: {frame_count}", 
                       (10, frame.shape[0] - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            # Hiển thị frame
            cv2.imshow(window_name, frame)
            
            # Kiểm tra phím nhấn
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                print("[VIDEO] Người dùng nhấn 'q' - thoát thủ công")
                break
            
            frame_count += 1
            
            # Gửi frame đến AI để phát hiện biển số (mỗi detection_interval frame)
            if frame_count % detection_interval == 0:
                print(f"[VIDEO] Frame {frame_count}: Đang kiểm tra biển số...")
                
                # Encode frame hiện tại thành base64
                success, buffer = cv2.imencode('.jpg', frame)
                if success:
                    base64_image = base64.b64encode(buffer).decode('utf-8')
                    
                    try:
                        # Gửi đến AI Server
                        payload = {'image': base64_image}
                        response = requests.post(config.LPR_API_URL, json=payload, timeout=5)
                        
                        start_time = time.time()

                        if response.status_code == 200:
                            data = response.json()
                            result = data.get('message', '')
                            
                            end_time = time.time()
                            total_time = round(end_time - start_time, 2)

                            if result and result != "No plate detected":
                                # Phát hiện biển số thành công!
                                print(f"[VIDEO] ✅ Phát hiện biển số: {result}")
                                
                                # Lưu ảnh cuối cùng
                                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                                os.makedirs("detected_plates", exist_ok=True)
                                final_image_path = f"detected_plates/final_{timestamp}_{result.replace('-', '_')}.jpg"
                                cv2.imwrite(final_image_path, frame)
                                print(f"[VIDEO] Đã lưu ảnh cuối: {final_image_path}")
                                
                                # Hiển thị kết quả trên frame cuối
                                cv2.putText(frame, f"PHAT HIEN: {result}", 
                                           (10, 100), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 3)
                                cv2.putText(frame, "Se dong sau 3 giay...", 
                                           (10, 140), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                                cv2.imshow(window_name, frame)
                                cv2.waitKey(3000)  # Hiển thị kết quả 3 giây
                                
                                return result, total_time, "Success"
                            else:
                                print(f"[VIDEO] Chưa phát hiện biển số rõ ràng...")
                        
                    except Exception as e:
                        print(f"[VIDEO] Lỗi gọi API: {e}")
                        # Tiếp tục chạy mà không dừng
                        
        return None, "Người dùng thoát thủ công"
        
    except Exception as e:
        return None, f"Lỗi camera: {e}"
        
    finally:
        if cap:
            cap.release()
        cv2.destroyAllWindows()
        print("[VIDEO] Đã đóng camera và cửa sổ")

def capture_single_frame_and_detect(camera_source=0, save_detected_plate=False):
    """
    # Chụp 1 ảnh duy nhất và phát hiện biển số (function cũ)
    """
    # Đây là function get_plate_number cũ, đổi tên để phân biệt
    return get_plate_number(camera_source, save_detected_plate)

# import cv2
# import requests
# import base64
# import threading
# import time
# import os
# from datetime import datetime
# import config  # File config của bạn

# # --- CẤU HÌNH TỐI ƯU CHO RTSP ---
# # Ép OpenCV dùng giao thức TCP thay vì UDP để hình ảnh không bị vỡ/xám
# os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp"

# # Biến cờ để kiểm soát việc gửi API (tránh gửi chồng chéo)
# is_sending_api = False 

# def send_image_to_ai_thread(image_base64, config_url, result_callback):
#     """
#     Hàm chạy ngầm (Background Thread) để gửi request.
#     Không làm đơ video khi mạng chậm.
#     """
#     global is_sending_api
#     try:
#         payload = {'image': image_base64}
#         # Tăng timeout lên 15s để an toàn với ảnh nặng
#         response = requests.post(config_url, json=payload, timeout=15) 
        
#         if response.status_code == 200:
#             data = response.json()
#             result = data.get('message', '')
#             if result and result != "No plate detected":
#                 result_callback(result) # Báo kết quả về main thread
#     except requests.exceptions.Timeout:
#         print("[Thread] Lỗi: Server phản hồi quá lâu (Timeout)")
#     except Exception as e:
#         print(f"[Thread] Lỗi khác: {e}")
#     finally:
#         is_sending_api = False # Mở khóa để frame tiếp theo được gửi

# def show_camera_and_detect_plate(camera_source, window_name="Camera - Press 'q' to quit"):
#     global is_sending_api
    
#     # Reset trạng thái khi bắt đầu hàm mới
#     is_sending_api = False
    
#     if config.MOCK_MODE:
#         print("[VIDEO_MOCK] Chế độ giả lập...")
#         input("Nhấn Enter để giả lập...")
#         return "51G-MOCK.88", 0, "Success"
    
#     cap = None
#     try:
#         print(f"[VIDEO] Đang kết nối RTSP: {camera_source}...")
#         cap = cv2.VideoCapture(camera_source)
        
#         # Mẹo giảm delay: Giảm bộ đệm xuống mức thấp nhất
#         cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

#         if not cap.isOpened():
#             return None, "Lỗi: Không thể mở camera"
        
#         cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
#         cv2.resizeWindow(window_name, 800, 600) # Kích thước cửa sổ hiển thị
        
#         frame_count = 0
#         detection_interval = 15 # Check mỗi 15 frame (khoảng 0.5 - 1s một lần)
#         detected_plate = None   # Biến lưu kết quả tìm được
        
#         # Hàm nhận kết quả từ Thread con
#         def on_plate_detected(plate_text):
#             nonlocal detected_plate
#             detected_plate = plate_text
#             print(f"[CALLBACK] ✅ Đã tìm thấy biển số: {plate_text}")

#         print("[VIDEO] Bắt đầu stream mượt (TCP + Threading)...")

#         while True:
#             # --- KHỬ DELAY RTSP (QUAN TRỌNG) ---
#             # Xả các frame cũ đang kẹt trong buffer để luôn lấy hình mới nhất
#             # Chỉ cần grab vài lần, không cần decode
#             for _ in range(2): 
#                 cap.grab()
                
#             ret, frame = cap.read()
#             if not ret:
#                 print("[VIDEO] Mất tín hiệu camera!")
#                 break

#             # --- HIỂN THỊ ---
#             # Nếu đã có kết quả từ quá khứ, vẽ lên màn hình
#             if detected_plate:
#                  cv2.putText(frame, f"KET QUA: {detected_plate}", (50, 100), 
#                              cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 0), 3)

#             cv2.imshow(window_name, frame)
            
#             # Xử lý phím thoát
#             key = cv2.waitKey(1) & 0xFF
#             if key == ord('q'):
#                 break
            
#             # --- LOGIC GỬI API ---
#             frame_count += 1
#             if frame_count % detection_interval == 0:
#                 # Chỉ gửi nếu Thread cũ đã chạy xong
#                 if not is_sending_api:
#                     # >>> BƯỚC XỬ LÝ ẢNH ĐỂ TRÁNH TIMEOUT <<<
                    
#                     # 1. Resize ảnh nhỏ lại (Max width 800px)
#                     h, w = frame.shape[:2]
#                     target_w = 800
#                     if w > target_w:
#                         scale = target_w / w
#                         target_h = int(h * scale)
#                         # Resize ảnh để gửi đi (ảnh hiển thị vẫn giữ nguyên hoặc resize riêng)
#                         frame_to_send = cv2.resize(frame, (target_w, target_h), interpolation=cv2.INTER_AREA)
#                     else:
#                         frame_to_send = frame

#                     # 2. Nén JPEG Quality xuống 70% (Giảm dung lượng cực nhiều)
#                     encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 70]
#                     success, buffer = cv2.imencode('.jpg', frame_to_send, encode_param)
                    
#                     if success:
#                         print(f"[VIDEO] Frame {frame_count}: Đang gửi ảnh (Size: {len(buffer)/1024:.1f} KB)...")
#                         base64_image = base64.b64encode(buffer).decode('utf-8')
                        
#                         # Khóa lại
#                         is_sending_api = True
                        
#                         # Tạo Thread gửi
#                         t = threading.Thread(target=send_image_to_ai_thread, 
#                                            args=(base64_image, config.LPR_API_URL, on_plate_detected))
#                         t.daemon = True 
#                         t.start()
#                 else:
#                     # Nếu đang bận thì bỏ qua, không spam server
#                     pass

#             # --- XỬ LÝ KHI TÌM THẤY ---
#             if detected_plate:
#                 # Lưu ảnh bằng chứng (Dùng ảnh gốc 'frame' cho nét)
#                 timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
#                 os.makedirs("detected_plates", exist_ok=True)
#                 path = f"detected_plates/{timestamp}_{detected_plate}.jpg"
#                 cv2.imwrite(path, frame)
#                 print(f"[VIDEO] Đã lưu: {path}")
                
#                 # Dừng hình 3 giây để người dùng kịp nhìn
#                 cv2.imshow(window_name, frame)
#                 cv2.waitKey(3000)
                
#                 return detected_plate, 0, "Success"

#     except Exception as e:
#         return None, f"Lỗi Runtime: {e}"
        
#     finally:
#         if cap:
#             cap.release()
#         cv2.destroyAllWindows()
#         print("[VIDEO] Đã đóng kết nối.")
#         return None, 0 , "User Exit"