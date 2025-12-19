import sys
import cv2
from PyQt5.QtWidgets import QApplication, QLabel, QMainWindow, QVBoxLayout, QWidget
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtCore import QThread, pyqtSignal, Qt

class VideoThread(QThread):
    # Signal gửi ảnh QImage về giao diện chính
    change_pixmap_signal = pyqtSignal(QImage)

    def run(self):
        self.cap = cv2.VideoCapture(4)
        if not self.cap.isOpened():
            print("Lỗi: Không thể mở camera.")
            return

        while True:
            ret, cv_img = self.cap.read()
            if ret:
                # 1. Convert BGR (OpenCV) -> RGB (Qt)
                rgb_image = cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB)
                h, w, ch = rgb_image.shape
                bytes_per_line = ch * w
                
                # 2. Tạo QImage từ dữ liệu
                qt_format = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format_RGB888)
                
                # 3. Gửi ảnh gốc về UI (để UI tự scale)
                self.change_pixmap_signal.emit(qt_format)
            else:
                break # Mất kết nối camera
    
    def stop(self):
        """Hàm dừng luồng an toàn"""
        if hasattr(self, 'cap') and self.cap.isOpened():
            self.cap.release()
        self.quit()
        self.wait()

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Camera PyQt5")
        self.resize(800, 600) # Kích thước mặc định

        # Label hiển thị ảnh
        self.image_label = QLabel(self)
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setStyleSheet("background-color: #2b2b2b;") # Nền tối cho dễ nhìn

        # Layout
        layout = QVBoxLayout()
        layout.addWidget(self.image_label)
        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

        # Khởi chạy luồng camera
        self.thread = VideoThread()
        self.thread.change_pixmap_signal.connect(self.update_image)
        self.thread.start()

    def update_image(self, qt_img):
        """Nhận ảnh và scale theo kích thước cửa sổ hiện tại"""
        # Lấy kích thước hiện tại của Label
        w = self.image_label.width()
        h = self.image_label.height()

        # Scale ảnh (KeepAspectRatio: giữ tỉ lệ, SmoothTransformation: làm mịn ảnh)
        scaled_pixmap = QPixmap.fromImage(qt_img).scaled(w, h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        
        self.image_label.setPixmap(scaled_pixmap)

    def closeEvent(self, event):
        """Sự kiện khi đóng cửa sổ"""
        self.thread.stop()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())