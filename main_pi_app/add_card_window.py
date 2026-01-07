"""
Màn hình thêm thẻ mới - Add New Card Window
"""
import sys
import threading
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QLineEdit, QTextEdit, QGroupBox, QMessageBox)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont

import config
import requests
import call_api_worker  # Import để dùng login()


class AddCardWindow(QWidget):
    """Cửa sổ độc lập để thêm user và card mới"""
    
    # Signals
    toast_signal = pyqtSignal(str, str)  # (message, type)
    log_signal = pyqtSignal(str)  # Signal riêng cho log (thread-safe)
    update_user_info_signal = pyqtSignal(str, str)  # (text, style) - Cập nhật thông tin user
    enable_scan_button_signal = pyqtSignal(bool)  # Enable/disable scan button
    enable_create_user_button_signal = pyqtSignal(bool, str)  # (enabled, text) - Enable/disable create user button
    user_data_created_signal = pyqtSignal(dict)  # Lưu user data khi tạo thành công
    
    def __init__(self, hardware_manager, parent=None):
        super().__init__(parent)
        self.hw = hardware_manager
        self.current_user_data = None  # Lưu thông tin user vừa tạo
        
        # Set window flags để tạo cửa sổ độc lập
        self.setWindowFlags(Qt.Window | Qt.WindowCloseButtonHint | Qt.WindowMinimizeButtonHint)
        
        self.setWindowTitle("➕ THÊM THẺ MỚI")
        self.setMinimumSize(600, 700)
        self.setStyleSheet("""
            QWidget {
                background-color: #ecf0f1;
                font-family: Arial;
            }
        """)
        
        self.initUI()
        
        # Kết nối signals
        self.log_signal.connect(self._append_log)
        self.update_user_info_signal.connect(self._update_user_info)
        self.enable_scan_button_signal.connect(self._enable_scan_button)
        self.enable_create_user_button_signal.connect(self._enable_create_user_button)
        self.user_data_created_signal.connect(self._save_user_data)
        
        # Kiểm tra token, nếu chưa có thì login
        if not config.JWT_TOKEN:
            self.log("🔐 Đang đăng nhập...")
            if call_api_worker.login():
                self.log("✅ Đăng nhập thành công!")
            else:
                self.log("❌ Lỗi đăng nhập! Kiểm tra API server.")
                self.toast_signal.emit("Không thể đăng nhập hệ thống", "error")
    
    def initUI(self):
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(20)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # === HEADER ===
        header = QLabel("➕ THÊM NGƯỜI DÙNG & THẺ MỚI")
        header.setAlignment(Qt.AlignCenter)
        header.setFont(QFont("Arial", 18, QFont.Bold))
        header.setStyleSheet("""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #3498db, stop:1 #2980b9);
            color: white;
            padding: 20px;
            border-radius: 10px;
        """)
        main_layout.addWidget(header)
        
        # === STEP 1: Tạo User ===
        grp_user = QGroupBox("📝 BƯỚC 1: TẠO NGƯỜI DÙNG MỚI")
        grp_user.setFont(QFont("Arial", 12, QFont.Bold))
        grp_user.setStyleSheet("""
            QGroupBox {
                background-color: white;
                border: 2px solid #bdc3c7;
                border-radius: 8px;
                padding: 15px;
                margin-top: 10px;
            }
            QGroupBox::title {
                color: #2c3e50;
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)
        user_layout = QVBoxLayout()
        user_layout.setSpacing(12)
        
        # User ID
        self.input_user_id = self.create_input_field("User ID:", "Nhập mã người dùng (vd: USER001)")
        user_layout.addLayout(self.input_user_id[0])
        
        # Name
        self.input_name = self.create_input_field("Họ tên:", "Nhập họ tên")
        user_layout.addLayout(self.input_name[0])
        
        # Email
        self.input_email = self.create_input_field("Email:", "Nhập email")
        user_layout.addLayout(self.input_email[0])
        
        # Password
        self.input_password = self.create_input_field("Mật khẩu:", "Nhập mật khẩu (tối thiểu 6 ký tự)")
        user_layout.addLayout(self.input_password[0])
        
        # Button Tạo User
        self.btn_create_user = QPushButton("✅ TẠO NGƯỜI DÙNG")
        self.btn_create_user.setMinimumHeight(45)
        self.btn_create_user.setFont(QFont("Arial", 12, QFont.Bold))
        self.btn_create_user.setCursor(Qt.PointingHandCursor)
        self.btn_create_user.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #229954;
            }
            QPushButton:pressed {
                background-color: #1e8449;
            }
            QPushButton:disabled {
                background-color: #95a5a6;
            }
        """)
        self.btn_create_user.clicked.connect(self.create_user)
        user_layout.addWidget(self.btn_create_user)
        
        grp_user.setLayout(user_layout)
        main_layout.addWidget(grp_user)
        
        # === STEP 2: Thêm Thẻ ===
        grp_card = QGroupBox("💳 BƯỚC 2: THÊM THẺ CHO NGƯỜI DÙNG")
        grp_card.setFont(QFont("Arial", 12, QFont.Bold))
        grp_card.setStyleSheet("""
            QGroupBox {
                background-color: white;
                border: 2px solid #bdc3c7;
                border-radius: 8px;
                padding: 15px;
                margin-top: 10px;
            }
            QGroupBox::title {
                color: #2c3e50;
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)
        card_layout = QVBoxLayout()
        card_layout.setSpacing(12)
        
        # Thông tin user đã tạo
        self.lbl_user_info = QLabel("⚠️ Vui lòng tạo người dùng trước")
        self.lbl_user_info.setAlignment(Qt.AlignCenter)
        self.lbl_user_info.setWordWrap(True)
        self.lbl_user_info.setFont(QFont("Arial", 10))
        self.lbl_user_info.setStyleSheet("""
            background-color: #f39c12;
            color: white;
            padding: 15px;
            border-radius: 6px;
        """)
        card_layout.addWidget(self.lbl_user_info)
        
        # Button Quét Thẻ
        self.btn_scan_card = QPushButton("📡 QUÉT THẺ RFID")
        self.btn_scan_card.setMinimumHeight(45)
        self.btn_scan_card.setFont(QFont("Arial", 12, QFont.Bold))
        self.btn_scan_card.setCursor(Qt.PointingHandCursor)
        self.btn_scan_card.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
            QPushButton:pressed {
                background-color: #21618c;
            }
            QPushButton:disabled {
                background-color: #95a5a6;
            }
        """)
        self.btn_scan_card.setEnabled(False)
        self.btn_scan_card.clicked.connect(self.scan_and_create_card)
        card_layout.addWidget(self.btn_scan_card)
        
        grp_card.setLayout(card_layout)
        main_layout.addWidget(grp_card)
        
        # === LOG ===
        grp_log = QGroupBox("📋 NHẬT KÝ")
        grp_log.setFont(QFont("Arial", 10, QFont.Bold))
        grp_log.setStyleSheet("""
            QGroupBox {
                background-color: white;
                border: 2px solid #bdc3c7;
                border-radius: 8px;
                padding: 10px;
                margin-top: 10px;
            }
        """)
        log_layout = QVBoxLayout()
        
        self.txt_log = QTextEdit()
        self.txt_log.setReadOnly(True)
        self.txt_log.setMaximumHeight(150)
        self.txt_log.setStyleSheet("""
            background-color: #2c3e50;
            color: #ecf0f1;
            border: none;
            border-radius: 5px;
            padding: 10px;
            font-family: Consolas, monospace;
            font-size: 11px;
        """)
        log_layout.addWidget(self.txt_log)
        
        grp_log.setLayout(log_layout)
        main_layout.addWidget(grp_log)
        
        # === BUTTONS ===
        btn_layout = QHBoxLayout()
        
        self.btn_close = QPushButton("❌ ĐÓNG")
        self.btn_close.setMinimumHeight(40)
        self.btn_close.setFont(QFont("Arial", 11, QFont.Bold))
        self.btn_close.setCursor(Qt.PointingHandCursor)
        self.btn_close.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 10px 20px;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
        """)
        self.btn_close.clicked.connect(self.close)
        btn_layout.addWidget(self.btn_close)
        
        main_layout.addLayout(btn_layout)
        main_layout.addStretch()
    
    def create_input_field(self, label_text, placeholder):
        """Tạo một input field với label"""
        layout = QHBoxLayout()
        
        label = QLabel(label_text)
        label.setFont(QFont("Arial", 10, QFont.Bold))
        label.setMinimumWidth(100)
        label.setStyleSheet("color: #2c3e50;")
        
        input_field = QLineEdit()
        input_field.setPlaceholderText(placeholder)
        input_field.setFont(QFont("Arial", 10))
        input_field.setMinimumHeight(35)
        input_field.setStyleSheet("""
            QLineEdit {
                border: 2px solid #bdc3c7;
                border-radius: 5px;
                padding: 5px 10px;
                background-color: white;
            }
            QLineEdit:focus {
                border: 2px solid #3498db;
            }
        """)
        
        layout.addWidget(label)
        layout.addWidget(input_field)
        
        return (layout, input_field)
    
    def _append_log(self, message):
        """Append log vào QTextEdit (chỉ gọi từ GUI thread)"""
        from datetime import datetime
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.txt_log.append(f"[{timestamp}] {message}")
    
    def _update_user_info(self, text, style):
        """Cập nhật label thông tin user (chỉ gọi từ GUI thread)"""
        self.lbl_user_info.setText(text)
        self.lbl_user_info.setStyleSheet(style)
    
    def _enable_scan_button(self, enabled):
        """Enable/disable nút quét thẻ (chỉ gọi từ GUI thread)"""
        self.btn_scan_card.setEnabled(enabled)
        if enabled:
            self.btn_scan_card.setText("📡 QUÉT THẺ RFID")
        else:
            self.btn_scan_card.setText("📡 ĐANG CHỜ QUÉT THẺ...")
    
    def _enable_create_user_button(self, enabled, text):
        """Enable/disable nút tạo user (chỉ gọi từ GUI thread)"""
        self.btn_create_user.setEnabled(enabled)
        self.btn_create_user.setText(text)
    
    def _save_user_data(self, user_data):
        """Lưu user data (chỉ gọi từ GUI thread)"""
        self.current_user_data = user_data
    
    def log(self, message):
        """Thêm log vào text edit (thread-safe)"""
        self.log_signal.emit(message)
    
    def create_user(self):
        """Gọi API để tạo user mới"""
        # Lấy dữ liệu từ form
        user_id = self.input_user_id[1].text().strip()
        name = self.input_name[1].text().strip()
        email = self.input_email[1].text().strip()
        password = self.input_password[1].text().strip()
        
        # Validate
        if not all([user_id, name, email, password]):
            self.log("❌ Vui lòng điền đầy đủ thông tin!")
            self.toast_signal.emit("Vui lòng điền đầy đủ thông tin!", "error")
            return
        
        if len(password) < 6:
          Lưu thông tin vào biến local để dùng trong thread
        local_name = name
        local_email = email
        local_password = password
        
        #   self.log("❌ Mật khẩu phải có ít nhất 6 ký tự!")
            self.toast_signal.emit("Mật khẩu phải có ít nhất 6 ký tự!", "error")
            return
        
        # Disable button
        self.btn_create_user.setEnabled(False)
        self.btn_create_user.setText("⏳ ĐANG TẠO...")
        self.log(f"Đang tạo người dùng: {user_id}...")
        
        # Gọi API trong thread riêng
        def api_call():
            try:
                url = f"{config.API_BASE_URL}/admin/create_user"
                headers = {
                    'Authorization': f'Bearer {config.JWT_TOKEN}',
                    'Content-Type': 'application/json'
                }# Lưu user data qua signal (thread-safe)
                        self.user_data_created_signal.emit(data['data'])
                        
                        self.log(f"✅ Tạo người dùng thành công!")
                        self.log(f"   📧 Email: {local_email}")
                        self.log(f"   🔑 Mật khẩu: {local_password}")
                        
                        # Cập nhật UI qua signal
                        user_info_text = (
                            f"✅ Người dùng: {local_name}\n"
                            f"📧 Email: {local_email}\n"
                            f"🔑 Mật khẩu: {local_password}"
                        )
                        user_info_style = """
                            background-color: #27ae60;
                            color: white;
                            padding: 15px;
                            border-radius: 6px;
                        """
                        self.update_user_info_signal.emit(user_info_text, user_info_style)
                        
                        # Enable button quét thẻ qua signal
                        self.enable_scan_button_signal.emit(True)
                        self.toast_signal.emit(f"Tạo người dùng {local_
                            f"📧 Email: {email}\n"
                            f"🔑 Mật khẩu: {password}"
                        )
                        user_info_style = """
                            background-color: #27ae60;
                            color: white;
                            padding: 15px;
                            border-radius: 6px;
                        """
                        self.update_user_info_signal.emit(user_info_text, user_info_style)
                        
                        # Enable button quét thẻ qua signal
                        self.enable_scan_button_signal.emit(True)
                        self.toast_signal.emit(f"Tạo người dùng {name} thành công!", "success")
                    else:
                        raise Exception(data.get('message', 'Unknown error'))
                elif response.status_code == 409:
                    error_msg = response.json().get('message', 'User ID hoặc Email đã tồn tại')
                    self.log(f"❌ Lỗi: {error_msg}")
                    self.toast_signal.emit(error_msg, "error")
                else:
                    error_msg = response.json().get('message', f'Lỗi {response.status_code}')
                    self.log(f"❌ Lỗi: {error_msg}")
                    self.toast_sig qua signal
                self.enable_create_user_button_signal.emit(True, 
                self.log(f"❌ Lỗi kết nối API: {e}")
                self.toast_signal.emit(f"Lỗi: {str(e)}", "error")
            
            finally:
                # Re-enable button
                self.btn_create_user.setEnabled(True)
                self.btn_create_user.setText("✅ TẠO NGƯỜI DÙNG")
        
        threading.Thread(target=api_call, daemon=True).start()
    
    def scan_and_create_card(self):
        """Quét thẻ RFID và tạo card mới"""
        if not self.current_user_data:
            self.log("❌ Lỗi: Chưa tạo người dùng!")
            self.toast_signal.emit("Vui lòng tạo người dùng trước!", "error")
            return
        
        # Lưu user data vào biến local để tránh race condition
        user_data = self.current_user_data.copy()
        
        # Disable button qua signal
        self.enable_scan_button_signal.emit(False)
        self.log("📡 Vui lòng quét thẻ RFID...")
        
        def scan_and_call_api():
            try:
                # Đọc thẻ RFID với mode "register"
                card_id = self.hw.wait_for_rfid_card(mode="register")
                
                if not card_id or card_id.lower() == 'exit':
                    self.log("❌ Hủy quét thẻ")
                    self.toast_signal.emit("Đã hủy quét thẻ", "warning")
                    # Re-enable button
                    self.enable_scan_button_signal.emit(True)
                    return
                
                self.log(f"📡 Đã quét thẻ: {card_id}")
                self.log(f"Đang tạo thẻ cho {user_data['name']}...")
                
                # Gọi API tạo thẻ
                url = f"{config.API_BASE_URL}/admin/cards"
                headers = {
                    'Authorization': f'Bearer {config.JWT_TOKEN}',
                    'Content-Type': 'application/json'
                }
                payload = {
                    "card_id": card_id,
                    "user_id": user_data['user_id'],
                    "license_plate": "99A12345",  # Mặc định
                    "owner_name": user_data['name']
                }
                
                response = requests.post(url, json=payload, headers=headers, timeout=config.API_TIMEOUT)
                
                if response.status_code == 201:
                    data = response.json()
                    if data.get('status') == 'success':
                        card_data = data['data']
                        self.log(f"")
                        self.log(f"🎉 ═══════════════════════════════════════")
                        self.log(f"✅ TẠO THẺ THÀNH CÔNG!")
                        self.log(f"═══════════════════════════════════════")
                        self.log(f"💳 Card ID: {card_data['card_id']}")
                        self.log(f"👤 Chủ thẻ: {card_data.get('owner_name', 'N/A')}")
                        self.log(f"🔢 Biển số: {card_data.get('license_plate', 'N/A')}")
                        self.log(f"💰 Số dư: {card_data['balance']:,} VNĐ")
                        self.log(f"✓ Trạng thái: {'Đang hoạt động' if card_data.get('is_active') else 'Chưa kích hoạt'}")
                        self.log(f"═══════════════════════════════════════")
                        self.log(f"")
                        
                        # Hiển thị toast thành công
                        success_msg = (
                            f"Đã tạo thẻ {card_id} thành công!\n"
                            f"Chủ thẻ: {card_data.get('owner_name', 'N/A')}"
                        )
                        self.toast_signal.emit(success_msg, "success")
                    else:
                        raise Exception(data.get('message', 'Unknown error'))
                else:
                    error_msg = response.json().get('message', f'Lỗi {response.status_code}')
                    self.log(f"❌ Lỗi tạo thẻ: {error_msg}")
                    self.toast_signal.emit(f"Lỗi tạo thẻ: {error_msg}", "error")
                    
            except Exception as e:
                self.log(f"❌ Lỗi: {e}")
                self.toast_signal.emit(f"Lỗi: {str(e)}", "error")
            
            finally:
                # Re-enable button - luôn enable lại để có thể quét thẻ tiếp
                self.enable_scan_button_signal.emit(True)
        
        threading.Thread(target=scan_and_call_api, daemon=True).start()
