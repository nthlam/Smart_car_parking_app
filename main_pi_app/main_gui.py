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
from PyQt5.QtWidgets import QApplication, QMainWindow, QLabel, QVBoxLayout, QWidget, QTextEdit, QGridLayout, QGroupBox, QGraphicsOpacityEffect
from PyQt5.QtCore import QThread, pyqtSignal, Qt, QTimer, QPropertyAnimation, QEasingCurve, QRect, pyqtProperty
from PyQt5.QtGui import QFont, QPixmap, QImage

import config
from control_hardware_worker import HardwareManager
import call_api_worker
import ai_worker

# --- TOAST NOTIFICATION (TRANSPARENT STYLE) ---
class ToastNotification(QLabel):
    def __init__(self, parent, message, toast_type="info"):
        super().__init__(parent)
        self.parent_widget = parent
        self.setText(message)
        
        # Set toast color based on type
        if toast_type == "success":
            bg_color = "rgba(46, 204, 113, 0.95)"  # Green with transparency
        elif toast_type == "error":
            bg_color = "rgba(231, 76, 60, 0.95)"  # Red with transparency
        elif toast_type == "warning":
            bg_color = "rgba(230, 126, 34, 0.95)"  # Orange with transparency
        else:
            bg_color = "rgba(52, 152, 219, 0.95)"  # Blue with transparency
        
        self.setText(f"{message}")
        
        # Styling
        self.setStyleSheet(f"""
            QLabel {{
                background-color: {bg_color};
                color: white;
                padding: 15px 25px;
                border-radius: 10px;
                font-size: 20px;
                font-weight: bold;
                border: 2px solid rgba(255, 255, 255, 0.3);
            }}
        """)
        self.setAlignment(Qt.AlignCenter)
        self.setWordWrap(True)
        self.setMaximumWidth(400)
        self.adjustSize()
        
        # Position at top center
        self.move(
            (parent.width() - self.width()) // 2,
            50
        )
        
        # Animation setup
        self.opacity_effect = QGraphicsOpacityEffect()
        self.setGraphicsEffect(self.opacity_effect)
        self.opacity_effect.setOpacity(0)
        
        # Fade in animation
        self.fade_in = QPropertyAnimation(self.opacity_effect, b"opacity")
        self.fade_in.setDuration(300)
        self.fade_in.setStartValue(0)
        self.fade_in.setEndValue(1)
        self.fade_in.setEasingCurve(QEasingCurve.InOutQuad)
        
        # Fade out animation
        self.fade_out = QPropertyAnimation(self.opacity_effect, b"opacity")
        self.fade_out.setDuration(300)
        self.fade_out.setStartValue(1)
        self.fade_out.setEndValue(0)
        self.fade_out.setEasingCurve(QEasingCurve.InOutQuad)
        self.fade_out.finished.connect(self.deleteLater)
        
    def show_toast(self):
        """Show toast with fade in, wait, then fade out"""
        self.show()
        self.raise_()
        self.fade_in.start()
        
        # Auto hide after 3 seconds
        QTimer.singleShot(3000, self.hide_toast)
    
    def hide_toast(self):
        """Fade out and delete"""
        self.fade_out.start()

# --- LUỒNG CAMERA (CHẠY LIÊN TỤC ĐỂ CĂN CHỈNH) ---
class CameraThread(QThread):
    change_pixmap_signal = pyqtSignal(np.ndarray) # Tín hiệu gửi ảnh (dạng mảng numpy)

    def run(self):
        # Mở camera (0 là camera mặc định)
        cam_number = 0
        cap = cv2.VideoCapture(cam_number)
        print(f"[Camera] Mở camera số {cam_number}")
        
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
                            self.log_signal.emit(f"[LPR] Phát hiện: {plate} ({processing_time}s) - Lần thử {attempt}")
                            results['plate_number'] = plate

                            # Lưu ảnh cuối cùng
                            ai_worker.detect(frame, save_detected_plate=True)
                            return
                        
                        elapsed = time.time() - start_time
                        self.log_signal.emit(f"[LPR] Lần {attempt}: Chưa phát hiện ({elapsed:.1f}s/{timeout}s)")
                        time.sleep(0.2)  # Đợi 0.2 giây trước khi thử lại
                    
                    # Hết thời gian timeout
                    self.log_signal.emit(f"[LPR] Timeout sau {timeout}s - {attempt} lần thử")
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
                        # Kiểm tra xem thẻ đã check-in chưa
                        existing_checkin = call_api_worker.load_checkin_info(card_id)
                        if existing_checkin:
                            self.log_signal.emit("❌ Thẻ này đã check-in rồi!")
                            self.log_signal.emit(f"⏰ Thời gian vào: {existing_checkin['login_time']}")
                            self.status_signal.emit("LỖI: ĐÃ CHECK-IN")
                            continue
                        
                        if info.get('balance', 0) >= config.BALANCE_THRESHOLD:
                            self.log_signal.emit("Số dư đủ. Đang check-in...")
                            
                            # Thực hiện check-in
                            success = call_api_worker.log_entry(card_id, plate, info)
                            
                            if success:
                                self.log_signal.emit("✅ Check-in thành công!")
                                self.status_signal.emit("MỜI XE VÀO")
                                self.hw.control_barrier("open")
                            else:
                                self.log_signal.emit("❌ Check-in thất bại! Có thể đã check-in rồi.")
                                self.status_signal.emit("LỖI: KHÔNG THỂ CHECK-IN")
                        else:
                            self.log_signal.emit("Không đủ tiền.")
                            self.status_signal.emit("KHÔNG ĐỦ TIỀN")
                    
                    elif self.current_mode == "checkout":
                        # CHẾ ĐỘ CHECK-OUT
                        # Đọc thông tin checkin từ meta file
                        checkin_info = call_api_worker.load_checkin_info(card_id)
                        
                        if not checkin_info:
                            self.log_signal.emit("Không tìm thấy thông tin check-in cho thẻ này")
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
        self.setWindowTitle("🚗 Smart Parking Management System")
        self.setMinimumSize(1200, 800)  # Kích thước tối thiểu
        self.resize(1400, 900)  # Kích thước mặc định
        
        # Set window style
        self.setStyleSheet("""
            QMainWindow {
                background-color: #ecf0f1;
            }
            QGroupBox {
                font-weight: bold;
                font-size: 13px;
                border: 2px solid #3498db;
                border-radius: 10px;
                margin-top: 20px;
                padding-top: 15px;
                background-color: #ffffff;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                left: 20px;
                top: 5px;
                padding: 2px 10px;
                background-color: #3498db;
                color: white;
                border-radius: 5px;
            }
            QLabel {
                color: #2c3e50;
            }
            QTextEdit {
                background-color: #ffffff;
                border: 1px solid #bdc3c7;
                border-radius: 6px;
                padding: 8px;
                font-family: 'Consolas', 'Monaco', monospace;
                font-size: 12px;
                line-height: 1.5;
            }
        """)
        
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
        from PyQt5.QtWidgets import QPushButton, QHBoxLayout, QFrame, QSplitter
        from PyQt5.QtCore import QSize
        
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QVBoxLayout(main_widget)
        main_layout.setContentsMargins(15, 15, 15, 15)
        main_layout.setSpacing(15)
        
        # === HEADER: Buttons ===
        header_frame = QFrame()
        header_frame.setStyleSheet("""
            QFrame {
                background-color: #34495e;
                border-radius: 10px;
                padding: 10px;
            }
        """)
        header_layout = QHBoxLayout(header_frame)
        
        # Button Đăng ký thẻ mới
        self.btn_add_card = QPushButton("➕ ĐĂNG KÝ THẺ MỚI")
        self.btn_add_card.setMinimumHeight(50)
        self.btn_add_card.setFont(QFont("Arial", 14, QFont.Bold))
        self.btn_add_card.setCursor(Qt.PointingHandCursor)
        self.btn_add_card.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 12px 25px;
            }
            QPushButton:hover {
                background-color: #229954;
            }
            QPushButton:pressed {
                background-color: #1e8449;
            }
        """)
        self.btn_add_card.clicked.connect(self.open_add_card_window)
        header_layout.addWidget(self.btn_add_card)
        
        # Spacer
        header_layout.addStretch()
        
        # Button Mode Toggle
        self.btn_mode_toggle = QPushButton("🚗 CHECK-IN MODE")
        self.btn_mode_toggle.setMinimumHeight(50)
        self.btn_mode_toggle.setFont(QFont("Arial", 16, QFont.Bold))
        self.btn_mode_toggle.setCursor(Qt.PointingHandCursor)
        self.btn_mode_toggle.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 12px 30px;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
            QPushButton:pressed {
                background-color: #21618c;
            }
        """)
        self.btn_mode_toggle.clicked.connect(self.toggle_mode)
        header_layout.addWidget(self.btn_mode_toggle)
        
        main_layout.addWidget(header_frame)
        
        # === CONTENT: Splitter để có thể resize ===
        content_splitter = QSplitter(Qt.Horizontal)
        content_splitter.setHandleWidth(10)
        content_splitter.setStyleSheet("""
            QSplitter::handle {
                background-color: #dcdde1;
                border-radius: 3px;
            }
            QSplitter::handle:hover {
                background-color: #95a5a6;
            }
        """)
        
        # === LEFT PANEL: Camera ===
        left_panel = QFrame()
        left_panel.setStyleSheet("""
            QFrame {
                background-color: white;
                border-radius: 10px;
                padding: 15px;
            }
        """)
        left_layout = QVBoxLayout(left_panel)
        
        camera_label = QLabel("📹 LIVE CAMERA")
        camera_label.setFont(QFont("Arial", 14, QFont.Bold))
        camera_label.setStyleSheet("color: #2c3e50; background: transparent;")
        left_layout.addWidget(camera_label)
        
        self.lbl_camera = QLabel("Đang tải Camera...")
        self.lbl_camera.setMinimumSize(480, 360)
        self.lbl_camera.setStyleSheet("""
            background-color: #2c3e50;
            border: 3px solid #34495e;
            border-radius: 8px;
            color: white;
            font-size: 14px;
        """)
        self.lbl_camera.setAlignment(Qt.AlignCenter)
        self.lbl_camera.setScaledContents(False)
        left_layout.addWidget(self.lbl_camera, 1)  # Stretch factor = 1
        
        content_splitter.addWidget(left_panel)
        
        # === RIGHT PANEL: Info & Status ===
        right_panel = QFrame()
        right_panel.setStyleSheet("""
            QFrame {
                background-color: transparent;
                border-radius: 0px;
                padding: 0px;
            }
        """)
        right_layout = QVBoxLayout(right_panel)
        right_layout.setSpacing(20)  # Tăng khoảng cách giữa các widget
        right_layout.setContentsMargins(10, 10, 10, 10)
        
        # Status Display
        self.lbl_status = QLabel("⏳ ĐANG KHỞI ĐỘNG...")
        self.lbl_status.setAlignment(Qt.AlignCenter)
        self.lbl_status.setFont(QFont("Arial", 18, QFont.Bold))
        self.lbl_status.setMinimumHeight(90)
        self.lbl_status.setStyleSheet("""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #95a5a6, stop:1 #7f8c8d);
            color: white;
            padding: 25px;
            border-radius: 12px;
            border: none;
        """)
        right_layout.addWidget(self.lbl_status)
        
        # Vehicle Info GroupBox
        grp_info = QGroupBox("🚘 THÔNG TIN XE")
        grp_info.setFont(QFont("Arial", 30, QFont.Bold))
        info_layout = QVBoxLayout()
        info_layout.setSpacing(15)  # Tăng spacing
        info_layout.setContentsMargins(15, 25, 15, 15)  # Thêm margin
        
        # Info labels with icons
        self.lbl_card = self.create_info_label("💳", "Mã thẻ", "---")
        self.lbl_owner = self.create_info_label("👤", "Chủ xe", "---")
        self.lbl_balance = self.create_info_label("💰", "Số dư", "---")
        self.lbl_plate = self.create_info_label("🔢", "Biển số", "---")
        
        for lbl in [self.lbl_card, self.lbl_owner, self.lbl_balance, self.lbl_plate]:
            info_layout.addWidget(lbl)
        
        grp_info.setLayout(info_layout)
        right_layout.addWidget(grp_info)
        
        # Log GroupBox
        grp_log = QGroupBox("📋 NHẬT KÝ HỆ THỐNG")
        grp_log.setFont(QFont("Arial", 30, QFont.Bold))
        log_layout = QVBoxLayout()
        log_layout.setContentsMargins(15, 25, 15, 15)  # Thêm margin
        
        self.txt_log = QTextEdit()
        self.txt_log.setReadOnly(True)
        self.txt_log.setMinimumHeight(220)
        log_layout.addWidget(self.txt_log)
        
        grp_log.setLayout(log_layout)
        right_layout.addWidget(grp_log, 1)  # Stretch factor
        
        content_splitter.addWidget(right_panel)
        
        # Set initial splitter sizes (60% camera, 40% info)
        content_splitter.setSizes([700, 500])
        
        main_layout.addWidget(content_splitter, 1)  # Stretch factor
    
    def create_info_label(self, icon, title, value):
        """Tạo label thông tin với icon và styling đẹp"""
        label = QLabel(f"{icon} <b>{title}:</b> <span style='color: #3498db;'>{value}</span>")
        label.setFont(QFont("Arial", 13))
        label.setStyleSheet("""
            padding: 10px;
            background-color: #f8f9fa;
            border-radius: 6px;
            border-left: 4px solid #3498db;
        """)
        label.setTextFormat(Qt.RichText)
        return label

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
            
            # Scale ảnh cho vừa khung Label, giữ tỷ lệ
            scaled_pixmap = p.scaled(
                self.lbl_camera.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
            self.lbl_camera.setPixmap(scaled_pixmap)
        except Exception as e:
            print(f"Error update image: {e}")

    # Các hàm update UI với notification popups
    def append_log(self, text): 
        self.txt_log.append(text)
        # Auto scroll to bottom
        self.txt_log.verticalScrollBar().setValue(
            self.txt_log.verticalScrollBar().maximum()
        )
    
    def update_card(self, card_id):
        self.lbl_card.setText(f"💳 <b>Mã thẻ:</b> <span style='color: #3498db;'>{card_id}</span>")
        self.lbl_plate.setText(f"🔢 <b>Biển số:</b> <span style='color: #f39c12;'>Đang quét...</span>")
    
    def update_info(self, info, plate):
        self.lbl_owner.setText(f"👤 <b>Chủ xe:</b> <span style='color: #3498db;'>{info.get('owner')}</span>")
        self.lbl_balance.setText(f"💰 <b>Số dư:</b> <span style='color: #27ae60;'>{info.get('balance'):,} VNĐ</span>")
        self.lbl_plate.setText(f"🔢 <b>Biển số:</b> <span style='color: #3498db;'>{plate}</span>")
    
    def update_status(self, text):
        self.lbl_status.setText(text)
        
        if "MỜI XE VÀO" in text:
            self.lbl_status.setStyleSheet("""
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #27ae60, stop:1 #229954);
                color: white;
                padding: 25px;
                border-radius: 12px;
                border: none;
            """)
            self.show_toast("Xe được phép vào bãi đỗ!", "success")
            
        elif "MỜI XE RA" in text:
            self.lbl_status.setStyleSheet("""
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #16a085, stop:1 #138d75);
                color: white;
                padding: 25px;
                border-radius: 12px;
                border: none;
            """)
            self.show_toast(text, "success")
            
        elif "KHÔNG ĐỦ TIỀN" in text or "THIẾU" in text:
            self.lbl_status.setStyleSheet("""
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #e67e22, stop:1 #d35400);
                color: white;
                padding: 25px;
                border-radius: 12px;
                border: none;
            """)
            self.show_toast(text, "warning")
            
        elif "LỖI" in text:
            self.lbl_status.setStyleSheet("""
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #e74c3c, stop:1 #c0392b);
                color: white;
                padding: 25px;
                border-radius: 12px;
                border: none;
            """)
            self.show_toast(text, "error")
            
        else:
            self.lbl_status.setStyleSheet("""
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #95a5a6, stop:1 #7f8c8d);
                color: white;
                padding: 25px;
                border-radius: 12px;
                border: none;
            """)
    
    def show_toast(self, message, toast_type="info"):
        """Show transparent toast notification"""
        toast = ToastNotification(self, message, toast_type)
        toast.show_toast()
    
    def open_add_card_window(self):
        """Mở cửa sổ đăng ký thẻ mới"""
        from add_card_window import AddCardWindow
        
        # Tạo cửa sổ mới (độc lập)
        self.add_card_window = AddCardWindow(self.logic_thread.hw, parent=None)
        
        # Kết nối signal để hiển thị toast trên main window
        self.add_card_window.toast_signal.connect(self.show_toast)
        
        # Hiển thị cửa sổ
        self.add_card_window.show()
        self.txt_log.append("[SYSTEM] 🆕 Đã mở màn hình đăng ký thẻ mới")
    
    def toggle_mode(self):
        """Chuyển đổi giữa chế độ Check-in và Check-out"""
        current = self.logic_thread.current_mode
        new_mode = "checkout" if current == "checkin" else "checkin"
        self.logic_thread.set_mode(new_mode)
        
        # Update button text và màu
        if new_mode == "checkin":
            self.btn_mode_toggle.setText("CHECK-IN MODE")
            self.btn_mode_toggle.setStyleSheet("""
                QPushButton {
                    background-color: #3498db;
                    color: white;
                    border: none;
                    border-radius: 8px;
                    padding: 12px 30px;
                }
                QPushButton:hover {
                    background-color: #2980b9;
                }
                QPushButton:pressed {
                    background-color: #21618c;
                }
            """)
        else:
            self.btn_mode_toggle.setText("CHECK-OUT MODE")
            self.btn_mode_toggle.setStyleSheet("""
                QPushButton {
                    background-color: #e74c3c;
                    color: white;
                    border: none;
                    border-radius: 8px;
                    padding: 12px 30px;
                }
                QPushButton:hover {
                    background-color: #c0392b;
                }
                QPushButton:pressed {
                    background-color: #a93226;
                }
            """)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ParkingApp()
    window.show()
    sys.exit(app.exec_())