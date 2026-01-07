import time
import config

# import RPi.GPIO as GPIO
# from mfrc522 import SimpleMFRC522

class HardwareManager:
    def __init__(self):
        """Khởi tạo phần cứng (GPIO, RFID Reader)."""
        if config.MOCK_MODE:
            print("[HW_MOCK] Khoi tao phan cung (CHE DO GIA LAP)")
        else:
            print("[HW_REAL] Khoi tao phan cung...")
            # self.rfid_reader = SimpleMFRC522()
            # GPIO.setmode(GPIO.BCM)
            # GPIO.setup(config.PIN_BARRIER_OPEN, GPIO.OUT)
            # GPIO.setup(config.PIN_LOOP_SENSOR, GPIO.IN, pull_up_down=GPIO.PUD_UP)
            pass

    def wait_for_rfid_card(self, mode="parking"):
        """
        Hàm BLOCKING - Chờ cho đến khi có thẻ quẹt.
        
        Args:
            mode (str): "parking" cho gửi xe, "register" cho đăng ký thẻ mới
        """
        print("\n------------------------------------")
        if mode == "register":
            print(">>> ĐĂNG KÝ THẺ MỚI - VUI LÒNG QUÉT THẺ RFID <<<")
        else:
            print(">>> HE THONG SAN SANG - DANG CHO QUET THE <<<")
        
        if config.MOCK_MODE:
            # GIẢ LẬP: Lấy ID từ input của terminal
            if mode == "register":
                card_id = input("[REGISTER] Nhap Card ID moi hoac 'exit' de huy: ")
            else:
                card_id = input("[MOCK] Nhap Card ID (thu '12345' '67890' 'loi') hoac 'exit' de thoat: ")
            
            if card_id.lower() == 'exit':
                if mode == "register":
                    return None  # Trả về None thay vì raise exception
                else:
                    raise KeyboardInterrupt # Gây sự kiện Ctrl+C để thoát main_loop
            return card_id
        else:
            # CODE THẬT:
            # try:
            #     card_id, text = self.rfid_reader.read()
            #     return str(card_id)
            # except Exception as e:
            #     print(f"Loi doc RFID: {e}")
            #     return None
            pass

    def control_barrier(self, action):
        """Giả lập điều khiển barrier và chờ xe đi qua."""
        if action == "open":
            print(f"[HW] GPIO: Mo barrier...")
            # CODE THẬT: GPIO.output(config.PIN_BARRIER_OPEN, GPIO.HIGH)
            
            print(f"[HW] ...Dang cho xe di qua (gia lap 5 giay)...")
            
            if config.MOCK_MODE:
                time.sleep(5) # Giả lập thời gian xe đi qua
            else:
                # CODE THẬT: Dùng cảm biến vòng từ
                # while GPIO.input(config.PIN_LOOP_SENSOR) == GPIO.HIGH:
                #    time.sleep(0.1) # Chờ cho đến khi xe đi qua
                # print("[HW] Cam bien: Xe da di qua")
                pass

            print(f"[HW] GPIO: Dong barrier.")
            # CODE THẬT: GPIO.output(config.PIN_BARRIER_OPEN, GPIO.LOW)
            
        elif action == "close":
            print(f"[HW] GPIO: Dong barrier.")
            # CODE THẬT: GPIO.output(config.PIN_BARRIER_OPEN, GPIO.LOW)
            pass

    def cleanup(self):
        """Dọn dẹp GPIO khi thoát."""
        if config.MOCK_MODE:
            print("[HW_MOCK] Don dep ket noi (Gia lap)")
        else:
            print("[HW_REAL] Don dep GPIO...")
            # GPIO.cleanup()
            pass