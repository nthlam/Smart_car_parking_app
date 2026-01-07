"""
APP ĐĂNG KÝ THẺ MỚI - REGISTER NEW CARD APP
Ứng dụng độc lập để đăng ký user và thẻ RFID mới
Chạy riêng: python3 register_gui.py
"""
import sys
import threading
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QLineEdit, QTextEdit, QGroupBox, QMessageBox)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont

import config
import requests
import call_api_worker
from control_hardware_worker import HardwareManager


class RegisterCardApp(QWidget):
    """Ứng dụng đăng ký thẻ mới"""
    
    # Signals
    log_signal = pyqtSignal(str)
    update_user_info_signal = pyqtSignal(str, str)
    enable_scan_button_signal = pyqtSignal(bool)
    enable_create_user_button_signal = pyqtSignal(bool, str)
    user_data_created_signal = pyqtSignal(dict)
    toast_signal = pyqtSignal(str, str)  # (message, type) - Thread-safe toast
    
    def __init__(self):
        super().__init__()
        self.hw = HardwareManager()
        self.current_user_data = None
        
        self.setWindowTitle("🎫 ĐĂNG KÝ THẺ MỚI - PARKING SYSTEM")
        self.setMinimumSize(700, 800)
        self.setStyleSheet("""
            QWidget {
                background-color: #2c3e50;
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
        self.toast_signal.connect(self._show_toast)  # Kết nối toast signal
        
        # Auto login
        self.log("🔐 Đang đăng nhập hệ thống...")
        if call_api_worker.login():
            self.log("✅ Đăng nhập thành công!")
        else:
            self.log("❌ Lỗi đăng nhập! Kiểm tra API server.")
    
    def initUI(self):
        """Khởi tạo giao diện"""
        main_layout = QVBoxLayout()
        main_layout.setSpacing(20)
        main_layout.setContentsMargins(30, 30, 30, 30)
        
        # ========== HEADER ==========
        header = QLabel("🎫 ĐĂNG KÝ THẺ MỚI")
        header.setAlignment(Qt.AlignCenter)
        header.setStyleSheet("""
            QLabel {
                background-color: #16a085;
                color: white;
                padding: 20px;
                font-size: 28px;
                font-weight: bold;
                border-radius: 10px;
            }
        """)
        main_layout.addWidget(header)
        
        # ========== FORM TẠO USER ==========
        form_group = QGroupBox("BƯỚC 1: TẠO NGƯỜI DÙNG MỚI")
        form_group.setStyleSheet("""
            QGroupBox {
                background-color: #34495e;
                color: white;
                font-size: 18px;
                font-weight: bold;
                border: 2px solid #1abc9c;
                border-radius: 8px;
                margin-top: 10px;
                padding: 15px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 5px;
            }
        """)
        form_layout = QVBoxLayout()
        
        # Input fields (tách label và input riêng)
        lbl_user_id, self.input_user_id = self._create_input("👤 Mã người dùng (user_id):", "VD: NV001, KH002")
        lbl_name, self.input_name = self._create_input("📝 Tên đầy đủ:", "VD: Nguyễn Văn A")
        lbl_email, self.input_email = self._create_input("📧 Email:", "VD: user@example.com")
        lbl_password, self.input_password = self._create_input("🔑 Mật khẩu:", "Tối thiểu 6 ký tự")
        
        # Thêm vào layout
        for lbl, inp in [(lbl_user_id, self.input_user_id), 
                         (lbl_name, self.input_name),
                         (lbl_email, self.input_email), 
                         (lbl_password, self.input_password)]:
            form_layout.addWidget(lbl)
            form_layout.addWidget(inp)
        
        # Button tạo user
        self.btn_create_user = QPushButton(" TẠO NGƯỜI DÙNG")
        self.btn_create_user.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                padding: 15px;
                font-size: 18px;
                font-weight: bold;
                border-radius: 8px;
                border: none;
            }
            QPushButton:hover {
                background-color: #229954;
            }
            QPushButton:disabled {
                background-color: #7f8c8d;
            }
        """)
        self.btn_create_user.clicked.connect(self.create_user)
        form_layout.addWidget(self.btn_create_user)
        
        form_group.setLayout(form_layout)
        main_layout.addWidget(form_group)
        
        # ========== THÔNG TIN USER ĐÃ TẠO ==========
        self.label_user_info = QLabel("⏳ Chờ tạo người dùng...")
        self.label_user_info.setAlignment(Qt.AlignLeft)
        self.label_user_info.setWordWrap(True)
        self.label_user_info.setStyleSheet("""
            QLabel {
                background-color: #7f8c8d;
                color: white;
                padding: 15px;
                border-radius: 6px;
                font-size: 14px;
            }
        """)
        main_layout.addWidget(self.label_user_info)
        
        # ========== QUÉT THẺ RFID ==========
        scan_group = QGroupBox("BƯỚC 2: QUÉT THẺ RFID")
        scan_group.setStyleSheet("""
            QGroupBox {
                background-color: #34495e;
                color: white;
                font-size: 18px;
                font-weight: bold;
                border: 2px solid #1abc9c;
                border-radius: 8px;
                margin-top: 10px;
                padding: 15px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 5px;
            }
        """)
        scan_layout = QVBoxLayout()
        
        self.btn_scan_card = QPushButton("📡 QUÉT THẺ RFID")
        self.btn_scan_card.setEnabled(False)
        self.btn_scan_card.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                padding: 20px;
                font-size: 20px;
                font-weight: bold;
                border-radius: 8px;
                border: none;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
            QPushButton:disabled {
                background-color: #7f8c8d;
            }
        """)
        self.btn_scan_card.clicked.connect(self.scan_and_create_card)
        scan_layout.addWidget(self.btn_scan_card)
        
        scan_group.setLayout(scan_layout)
        main_layout.addWidget(scan_group)
        
        # ========== LOG ==========
        log_group = QGroupBox("📋 NHẬT KÝ HOẠT ĐỘNG")
        log_group.setStyleSheet("""
            QGroupBox {
                background-color: #34495e;
                color: white;
                font-size: 16px;
                font-weight: bold;
                border: 2px solid #1abc9c;
                border-radius: 8px;
                margin-top: 10px;
                padding: 15px;
            }
        """)
        log_layout = QVBoxLayout()
        
        self.txt_log = QTextEdit()
        self.txt_log.setReadOnly(True)
        self.txt_log.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                color: #00ff00;
                font-family: 'Courier New', monospace;
                font-size: 13px;
                padding: 10px;
                border: 1px solid #555;
                border-radius: 5px;
            }
        """)
        log_layout.addWidget(self.txt_log)
        
        log_group.setLayout(log_layout)
        main_layout.addWidget(log_group)
        
        self.setLayout(main_layout)
    
    def _create_input(self, label_text, placeholder):
        """Tạo label + input field"""
        label = QLabel(label_text)
        label.setStyleSheet("color: white; font-size: 14px; margin-top: 5px;")
        
        input_field = QLineEdit()
        input_field.setPlaceholderText(placeholder)
        input_field.setStyleSheet("""
            QLineEdit {
                background-color: #ecf0f1;
                color: #2c3e50;
                padding: 10px;
                font-size: 14px;
                border-radius: 5px;
                border: 2px solid #bdc3c7;
            }
            QLineEdit:focus {
                border: 2px solid #3498db;
            }
        """)
        
        return label, input_field
    
    # ========== SIGNAL SLOTS (THREAD-SAFE UI UPDATES) ==========
    
    def _append_log(self, message):
        """Thêm log vào text edit (chỉ gọi từ GUI thread)"""
        self.txt_log.append(message)
    
    def _update_user_info(self, text, style):
        """Cập nhật thông tin user (chỉ gọi từ GUI thread)"""
        self.label_user_info.setText(text)
        self.label_user_info.setStyleSheet(style)
    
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
    
    def _show_toast(self, message, toast_type):
        """Hiển thị toast (chỉ gọi từ GUI thread)"""
        if toast_type == "success":
            QMessageBox.information(self, "Thành công", message)
        elif toast_type == "error":
            QMessageBox.critical(self, "Lỗi", message)
        else:
            QMessageBox.information(self, "Thông báo", message)
    
    # ========== BUSINESS LOGIC ==========
    
    def create_user(self):
        """Tạo người dùng mới qua API"""
        user_id = self.input_user_id.text().strip()
        name = self.input_name.text().strip()
        email = self.input_email.text().strip()
        password = self.input_password.text().strip()
        
        # Validate
        if not all([user_id, name, email, password]):
            self.toast_signal.emit("Vui lòng điền đầy đủ thông tin!", "error")
            return
        
        if len(password) < 6:
            self.toast_signal.emit("Mật khẩu phải có ít nhất 6 ký tự!", "error")
            return
        
        # Disable button
        self.btn_create_user.setEnabled(False)
        self.btn_create_user.setText("⏳ ĐANG TẠO...")
        self.log(f"Đang tạo người dùng: {user_id}...")
        
        # Lưu thông tin vào biến local để dùng trong thread
        local_user_id = user_id
        local_name = name
        local_email = email
        local_password = password
        
        # Gọi API trong thread riêng
        def api_call():
            try:
                url = f"{config.API_BASE_URL}/admin/create_user"
                payload = {
                    "user_id": local_user_id,
                    "name": local_name,
                    "email": local_email,
                    "password": local_password
                }
                headers = {
                    "Authorization": f"Bearer {config.JWT_TOKEN}",
                    "Content-Type": "application/json"
                }
                
                response = requests.post(url, json=payload, headers=headers, timeout=5)
                
                if response.status_code == 201:
                    data = response.json()
                    if data.get('status') == 'success':
                        # Lưu user data qua signal (thread-safe)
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
                        self.toast_signal.emit(f"Tạo người dùng {local_name} thành công!", "success")
                    else:
                        raise Exception(data.get('message', 'Unknown error'))
                else:
                    raise Exception(f"HTTP {response.status_code}: {response.text}")
            
            except Exception as e:
                self.log(f"❌ Lỗi kết nối API: {e}")
                self.toast_signal.emit(f"Lỗi: {str(e)}", "error")
            
            finally:
                # Re-enable button qua signal
                self.enable_create_user_button_signal.emit(True, "✅ TẠO NGƯỜI DÙNG")
        
        threading.Thread(target=api_call, daemon=True).start()
    
    def scan_and_create_card(self):
        """Quét thẻ RFID và tạo card qua API"""
        if not self.current_user_data:
            self.toast_signal.emit("Vui lòng tạo người dùng trước!", "error")
            return
        
        self.log("📡 Đang chờ quét thẻ RFID...")
        self.enable_scan_button_signal.emit(False)
        
        def scan_thread():
            try:
                # Tạo bản sao local của user data
                user_data = self.current_user_data.copy()
                
                # Đọc thẻ RFID
                self.log("👉 Vui lòng đưa thẻ RFID vào đầu đọc...")
                card_id = self.hw.wait_for_rfid_card(mode="register")
                
                if card_id is None:
                    self.log("⚠️ Hủy quét thẻ.")
                    self.enable_scan_button_signal.emit(True)
                    return
                
                self.log(f"✅ Đã quét thẻ: {card_id}")
                self.log(f"Đang đăng ký thẻ cho user: {user_data['name']}...")
                
                # Gọi API tạo card
                url = f"{config.API_BASE_URL}/admin/cards"
                payload = {
                    "user_id": user_data['user_id'],
                    "card_id": card_id,
                    "license_plate": "99A99999",  # Biển số mặc định
                    "owner_name": user_data['name']  # Lấy tên từ user data
                }
                headers = {
                    "Authorization": f"Bearer {config.JWT_TOKEN}",
                    "Content-Type": "application/json"
                }
                
                response = requests.post(url, json=payload, headers=headers, timeout=5)
                
                if response.status_code == 201:
                    data = response.json()
                    if data.get('status') == 'success':
                        card_data = data['data']
                        self.log(f"✅ Đăng ký thẻ thành công!")
                        self.log(f"   🎫 Card ID: {card_data['card_id']}")
                        self.log(f"   👤 User: {user_data['name']}")
                        self.log(f"   📧 Email: {user_data['email']}")
                        
                        success_msg = (
                            f"ĐĂNG KÝ THÀNH CÔNG!\n"
                            f"🎫 Thẻ: {card_id}\n"
                            f"👤 User: {user_data['name']}\n"
                            f"📧 Email: {user_data['email']}"
                        )
                        self.toast_signal.emit(success_msg, "success")
                        
                        # Reset form để đăng ký tiếp
                        self.input_user_id.clear()
                        self.input_name.clear()
                        self.input_email.clear()
                        self.input_password.clear()
                        self.current_user_data = None
                        self.update_user_info_signal.emit(
                            "⏳ Chờ tạo người dùng...",
                            "background-color: #7f8c8d; color: white; padding: 15px; border-radius: 6px;"
                        )
                        self.enable_scan_button_signal.emit(False)
                    else:
                        raise Exception(data.get('message', 'Unknown error'))
                else:
                    raise Exception(f"HTTP {response.status_code}: {response.text}")
            
            except Exception as e:
                self.log(f"❌ Lỗi: {e}")
                self.toast_signal.emit(f"Lỗi đăng ký thẻ: {str(e)}", "error")
                self.enable_scan_button_signal.emit(True)
        
        threading.Thread(target=scan_thread, daemon=True).start()


def main():
    """Entry point"""
    app = QApplication(sys.argv)
    window = RegisterCardApp()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
