# # fix logic 
# # add Qlabel camera
# # add read rc552

# mình muốn dự án sau này sẽ scale to hơn nhiều nên thiết kế lại cấu trúc
# cho mình cũng được, gồm nhiều file cũng được. sau đó giải thích hàm nào gọi đến hàm nào cho tôi.

import sys
import time
import threading
import cv2  # Cần import cv2 để xử lý ảnh
import numpy as np
from PyQt5.QtWidgets import QApplication, QMainWindow, QLabel, QVBoxLayout, QWidget, QTextEdit, QGridLayout, QGroupBox
from PyQt5.QtCore import QThread, pyqtSignal, Qt
from PyQt5.QtGui import QFont, QPixmap, QImage

import config
from control_hardware_worker import HardwareManager
import call_api_worker
import ai_worker

# --- LUỒNG CAMERA (CHẠY LIÊN TỤC ĐỂ CĂN CHỈNH) ---
class CameraThread(QThread):
    change_pixmap_signal = pyqtSignal(np.ndarray) # Tín hiệu gửi ảnh (dạng mảng numpy)

    def run(self):
        # Mở camera (0 là camera mặc định)
        cap = cv2.VideoCapture(0)
        
        while True:
            ret, frame = cap.read()
            if ret:
                # Gửi ảnh về Main Thread để hiển thị
                self.change_pixmap_signal.emit(frame)
                
                # Lưu ảnh vào biến toàn cục hoặc config để logic LPR có thể lấy dùng ngay
                config.CURRENT_FRAME = frame 
            time.sleep(0.03) # ~30 FPS

# --- LUỒNG LOGIC (RFID & LPR) ---
class ParkingLogicThread(QThread):
    log_signal = pyqtSignal(str)
    card_signal = pyqtSignal(str)
    result_signal = pyqtSignal(dict, str)
    status_signal = pyqtSignal(str)
    
    def __init__(self):
        super().__init__()
        self.current_mode = "checkin"  # "checkin" hoặc "checkout"
    
    def set_mode(self, mode):
        """Đổi mode giữa checkin và checkout"""
        self.current_mode = mode
        self.log_signal.emit(f">>> ĐÃ CHUYỂN SANG CHỂ ĐỘ: {mode.upper()} <<<")

    def run(self):
        self.hw = HardwareManager()
        self.log_signal.emit(">>> HỆ THỐNG SẴN SÀNG <<<")

        try:
            while True:
                # 1. Chờ thẻ
                self.status_signal.emit("Đang chờ quẹt thẻ...")
                card_id = self.hw.wait_for_rfid_card()   # GET card_id
                time.sleep(1) 
                
                if not card_id: continue

                self.log_signal.emit(f"[Logic] Nhận diện thẻ: {card_id}")
                self.card_signal.emit(card_id)
                self.status_signal.emit("Đang xử lý...")

                # Lấy ảnh hiện tại từ Camera đang chạy
                current_frame = getattr(config, 'CURRENT_FRAME', None)

                results = {}
                
                def api_worker():
                    self.log_signal.emit("[API] Đang check thẻ...")
                    info, status, msg = call_api_worker.get_card_info(card_id) # GET info /api/admin/cards/{card_id}
                    if info: 
                        results['info'] = info
                        self.result_signal.emit(info, "xxA-xxx.yy")  
                    else:
                        results['error_msg'] = msg
                        results['status'] = status
                    print(f"[API] Kết quả: {msg} status: {status} info: {info}")
                    

                def detect_plate_worker():
                    self.log_signal.emit("[LPR] Đang nhận diện biển số...")
                    timeout = config.LPR_TIMEOUT_SECONDS
                    start_time = time.time()
                    attempt = 0
                    
                    while time.time() - start_time < timeout:
                        attempt += 1
                        frame = getattr(config, 'CURRENT_FRAME', None)
                        
                        if frame is None:
                            self.log_signal.emit(f"[LPR] Lần {attempt}: Không có frame")
                            time.sleep(0.2)
                            continue
                        
                        # detect
                        plate, processing_time, status = ai_worker.detect(frame, save_detected_plate=False)
                        
                        if plate and status == "Success":
                            self.log_signal.emit(f"[LPR] ✅ Phát hiện: {plate} ({processing_time}s) - Lần thử {attempt}")
                            results['plate_number'] = plate

                            # Lưu ảnh cuối cùng
                            ai_worker.detect(frame, save_detected_plate=True)
                            return
                        
                        elapsed = time.time() - start_time
                        self.log_signal.emit(f"[LPR] Lần {attempt}: Chưa phát hiện ({elapsed:.1f}s/{timeout}s)")
                        time.sleep(0.2)  # Đợi 0.2 giây trước khi thử lại
                    
                    # Hết thời gian timeout
                    self.log_signal.emit(f"[LPR] ❌ Timeout sau {timeout}s - {attempt} lần thử")
                    results['error_msg'] = f"Không nhận diện được biển số sau {timeout}s"

                api_thread = threading.Thread(target=api_worker)
                detect_plate_worker_thread = threading.Thread(target=detect_plate_worker)
                # tao 2 luong chay song song
                api_thread.start(); detect_plate_worker_thread.start()
                api_thread.join(); detect_plate_worker_thread.join()

                # Xử lý kết quả (Giống cũ)
                if 'error_msg' in results:
                    self.log_signal.emit(f"[Lỗi] {results['error_msg']}")
                    self.status_signal.emit(f"LỖI: {results['error_msg']}")
                    continue

                if 'info' in results and 'plate_number' in results:
                    info = results['info']
                    plate = results['plate_number']
                    self.result_signal.emit(info, plate)

                    # XỬ LÝ THEO MODE
                    if self.current_mode == "checkin":
                        # CHẾ ĐỘ CHECK-IN
                        if info.get('balance', 0) >= config.BALANCE_THRESHOLD:
                            self.log_signal.emit("Số dư đủ. Mở Barrier.")
                            self.status_signal.emit("MỜI XE VÀO")
                            call_api_worker.log_entry(card_id, plate, info)
                            self.hw.control_barrier("open")
                        else:
                            self.log_signal.emit("Không đủ tiền.")
                            self.status_signal.emit("KHÔNG ĐỦ TIỀN")
                    
                    elif self.current_mode == "checkout":
                        # CHẾ ĐỘ CHECK-OUT
                        # Đọc thông tin checkin từ meta file
                        checkin_info = call_api_worker.load_checkin_info(card_id)
                        
                        if not checkin_info:
                            self.log_signal.emit("❌ Không tìm thấy thông tin check-in cho thẻ này")
                            self.status_signal.emit("LỖI: CHƯA CHECK-IN")
                            continue
                        
                        # Tính thời gian đỗ xe
                        from datetime import datetime
                        checkin_time = datetime.fromisoformat(checkin_info['login_time'])
                        checkout_time = datetime.now()
                        parking_duration = checkout_time - checkin_time
                        hours = parking_duration.total_seconds() / 3600
                        
                        if checkin_info['plate_number'] != plate:
                            self.log_signal.emit("❌ Biển số không khớp với lúc check-in")
                            self.status_signal.emit("LỖI: BIỂN SỐ KHÔNG KHỚP")
                            continue
                        # Tính phí (làm tròn lên)
                        import math
                        fee = math.ceil(hours) * config.PARKING_FEE_PER_HOUR
                        
                        self.log_signal.emit(f"⏱ Thời gian đỗ: {hours:.2f} giờ")
                        self.log_signal.emit(f"💰 Phí đỗ xe: {fee:,} VNĐ")
                        self.log_signal.emit(f"💳 Số dư hiện tại: {info['balance']:,} VNĐ")
                        
                        # Kiểm tra số dư
                        if info['balance'] < fee:
                            self.log_signal.emit("❌ SỐ DƯ KHÔNG ĐỦ ĐỂ THANH TOÁN")
                            self.status_signal.emit(f"THIẾU {fee - info['balance']:,} VNĐ")
                            continue
                        
                        # Gọi API checkout
                        success = call_api_worker.log_exit(card_id, plate, fee)
                        
                        if success:
                            new_balance = info['balance'] - fee
                            self.log_signal.emit(f"✅ Checkout thành công!")
                            self.log_signal.emit(f"💵 Số dư còn lại: {new_balance:,} VNĐ")
                            self.log_signal.emit(f"🗑️ Đã xóa thông tin check-in")
                            self.status_signal.emit(f"MỜI XE RA - Còn {new_balance:,} VNĐ")
                            self.hw.control_barrier("open")
                        else:
                            self.log_signal.emit("❌ Lỗi khi checkout")
                            self.status_signal.emit("LỖI CHECKOUT")

        except Exception as e:
            self.log_signal.emit(f"Lỗi Fatal: {e}")
        finally:
            self.hw.cleanup()

# --- GIAO DIỆN CHÍNH ---
class ParkingApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Hệ Thống Quản Lý Bãi Xe (Camera Live)")
        self.resize(1000, 700)
        self.initUI()
        
        # 1. Khởi động luồng Camera
        self.camera_thread = CameraThread()
        self.camera_thread.change_pixmap_signal.connect(self.update_image)
        self.camera_thread.start()

        # 2. Khởi động luồng Logic
        self.logic_thread = ParkingLogicThread()
        self.connect_signals()
        self.logic_thread.start()

    def initUI(self):
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QGridLayout()
        main_widget.setLayout(layout)

        # Cột 1: Camera View (Để căn chỉnh)
        self.lbl_camera = QLabel("Đang tải Camera...")
        self.lbl_camera.setFixedSize(640, 480) # Kích thước chuẩn
        self.lbl_camera.setStyleSheet("background-color: black; border: 2px solid green;")
        self.lbl_camera.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.lbl_camera, 0, 0, 2, 1) # Chiếm 2 hàng

        # Cột 2: Thông tin & Trạng thái
        right_panel = QVBoxLayout()
        
        # Mode Toggle Button
        from PyQt5.QtWidgets import QPushButton, QHBoxLayout
        mode_layout = QHBoxLayout()
        self.btn_mode_toggle = QPushButton("🔄 CHẾ ĐỘ: CHECK-IN")
        self.btn_mode_toggle.setFont(QFont("Arial", 14, QFont.Bold))
        self.btn_mode_toggle.setStyleSheet(
            "background-color: #3498db; color: white; padding: 10px; border-radius: 5px;"
        )
        self.btn_mode_toggle.clicked.connect(self.toggle_mode)
        mode_layout.addWidget(self.btn_mode_toggle)
        right_panel.addLayout(mode_layout)
        
        # Trạng thái
        self.lbl_status = QLabel("KHỞI ĐỘNG...")
        self.lbl_status.setAlignment(Qt.AlignCenter)
        self.lbl_status.setFont(QFont("Arial", 20, QFont.Bold))
        self.lbl_status.setStyleSheet("background-color: #2c3e50; color: white; padding: 10px;")
        right_panel.addWidget(self.lbl_status)

        # Thông tin xe
        grp_info = QGroupBox("Thông tin xe")
        info_layout = QVBoxLayout()
        self.lbl_card = QLabel("Mã thẻ: ---")
        self.lbl_owner = QLabel("Chủ xe: ---")
        self.lbl_balance = QLabel("Số dư: ---")
        self.lbl_plate = QLabel("Biển số: ---")
        for lbl in [self.lbl_card, self.lbl_owner, self.lbl_balance, self.lbl_plate]:
            lbl.setFont(QFont("Arial", 12))
            info_layout.addWidget(lbl)
        grp_info.setLayout(info_layout)
        right_panel.addWidget(grp_info)

        # Log
        grp_log = QGroupBox("Log")
        log_layout = QVBoxLayout()
        self.txt_log = QTextEdit()
        self.txt_log.setReadOnly(True)
        log_layout.addWidget(self.txt_log)
        grp_log.setLayout(log_layout)
        right_panel.addWidget(grp_log)

        # Add layout phải vào grid
        layout.addLayout(right_panel, 0, 1, 2, 1)

    def connect_signals(self):
        self.logic_thread.log_signal.connect(self.append_log)
        self.logic_thread.card_signal.connect(self.update_card)
        self.logic_thread.result_signal.connect(self.update_info)
        self.logic_thread.status_signal.connect(self.update_status)

    # --- HÀM CẬP NHẬT ẢNH CAMERA ---
    def update_image(self, cv_img):
        """Chuyển đổi ảnh OpenCV sang QPixmap để hiển thị lên Label"""
        try:
            rgb_image = cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB)
            h, w, ch = rgb_image.shape
            bytes_per_line = ch * w
            convert_to_Qt_format = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format_RGB888)
            p = QPixmap.fromImage(convert_to_Qt_format)
            
            # Scale ảnh cho vừa khung Label
            self.lbl_camera.setPixmap(p.scaled(self.lbl_camera.width(), self.lbl_camera.height(), Qt.KeepAspectRatio))
        except Exception as e:
            print(f"Error update image: {e}")

    # Các hàm update UI cũ
    def append_log(self, text): self.txt_log.append(text)
    def update_card(self, card_id):
        self.lbl_card.setText(f"Mã thẻ: {card_id}")
        self.lbl_plate.setText("Biển số: Đang quét...")
    def update_info(self, info, plate):
        self.lbl_owner.setText(f"Chủ xe: {info.get('owner')}")
        self.lbl_balance.setText(f"Số dư: {info.get('balance'):,}")
        self.lbl_plate.setText(f"Biển số: {plate}")
    def update_status(self, text):
        self.lbl_status.setText(text)
        if "MỜI" in text: self.lbl_status.setStyleSheet("background-color: #27ae60; color: white;")
        elif "KHÔNG" in text or "LỖI" in text or "THIẾU" in text: self.lbl_status.setStyleSheet("background-color: #c0392b; color: white;")
    
    def toggle_mode(self):
        """Chuyển đổi giữa chế độ Check-in và Check-out"""
        current = self.logic_thread.current_mode
        new_mode = "checkout" if current == "checkin" else "checkin"
        self.logic_thread.set_mode(new_mode)
        
        # Update button text và màu
        if new_mode == "checkin":
            self.btn_mode_toggle.setText("MODE: CHECK-IN")
            self.btn_mode_toggle.setStyleSheet(
                "background-color: #3498db; color: white; padding: 10px; border-radius: 5px;"
            )
        else:
            self.btn_mode_toggle.setText("MODE: CHECK-OUT")
            self.btn_mode_toggle.setStyleSheet(
                "background-color: #e74c3c; color: white; padding: 10px; border-radius: 5px;"
            )

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ParkingApp()
    window.show()
    sys.exit(app.exec_())