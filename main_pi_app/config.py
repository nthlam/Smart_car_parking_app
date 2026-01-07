# Chế độ chạy
MOCK_MODE = True  # Đặt là True để test với input terminal, False khi dùng RFID thật

# Thời gian timeout khi gọi LPR API (giây)
LPR_TIMEOUT_SECONDS = 4

# API Server (check thẻ, log)
API_BASE_URL = "http://localhost:3000"
API_TIMEOUT = 20.0  # 5 giây timeout

# AI Server (LPR)
LPR_API_URL = "http://0.0.0.0:8000/get_plate"
LPR_API_TIMEOUT = 20.0 # Timeout khi gọi AI server

# JWT Token (sẽ được set sau khi login)
JWT_TOKEN = None

# Logic nghiệp vụ
BALANCE_THRESHOLD = 50000 # Ngưỡng tiền
META_FILES_DIR = "/home/lam/iot_btl/main_pi_app/meta_data"
PARKING_FEE_PER_HOUR = 5000  # Phí đỗ xe mỗi giờ (VNĐ)

WINDOW_TITLE = "Parking Management System"
REFRESH_INTERVAL = 100  # milliseconds

# User credentials (để auto-login)
API_USER_EMAIL = "admin1@gmail.com"  # Thay bằng email thật
API_USER_PASSWORD = "123456789"        # Thay bằng password thật