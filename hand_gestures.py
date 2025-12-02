import cv2
import mediapipe as mp
import serial
import time

# =============== CẤU HÌNH ===============
SERIAL_PORT = 'COM5'   # ⚠️ sửa thành cổng Arduino của bạn
BAUD_RATE = 9600
USE_SERIAL = True      # = False nếu muốn test không cần Arduino

FRAME_WIDTH = 960
FRAME_HEIGHT = 640
# =======================================

mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils
mp_styles = mp.solutions.drawing_styles


def open_serial():
    if not USE_SERIAL:
        return None
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=0)
        time.sleep(2)  # đợi Arduino reset
        print(f"[INFO] Đã kết nối Arduino ở {SERIAL_PORT}")
        return ser
    except Exception as e:
        print(f"[WARNING] Không mở được cổng {SERIAL_PORT}: {e}")
        print("→ Chạy ở chế độ không gửi dữ liệu qua Arduino.")
        return None


def send_to_arduino(ser, num):
    if ser is None:
        return
    num = max(0, min(5, int(num)))
    try:
        ser.write((str(num) + '\n').encode('utf-8'))
    except Exception as e:
        print(f"[ERROR] Lỗi Serial: {e}")


def count_fingers(landmarks, hand_label: str):
    """
    Đếm số ngón tay giơ lên (0..5).
    hand_label: 'Left' hoặc 'Right'
    """
    # Chỉ số landmark
    TIP_IDS = [4, 8, 12, 16, 20]   # Thumb, Index, Middle, Ring, Pinky
    PIP_IDS = [3, 6, 10, 14, 18]   # Đốt giữa tương ứng

    fingers = [0] * 5

    # --- Ngón cái ---
    thumb_tip = landmarks.landmark[TIP_IDS[0]]
    thumb_mcp = landmarks.landmark[2]  # MCP ngón cái
    # Trục x: tay phải thì ngón cái nằm bên trái, tay trái ngược lại
    x_diff = thumb_tip.x - thumb_mcp.x
    THUMB_THRESH = 0.02  # ngưỡng nhỏ

    if hand_label == 'Right':
        # Tay phải: ngón cái duỗi → tip.x < mcp.x
        if x_diff < -THUMB_THRESH:
            fingers[0] = 1
    else:  # 'Left'
        # Tay trái: ngón cái duỗi → tip.x > mcp.x
        if x_diff > THUMB_THRESH:
            fingers[0] = 1

    # --- 4 ngón còn lại: so tip.y với pip.y ---
    for i in range(1, 5):
        tip = landmarks.landmark[TIP_IDS[i]]
        pip = landmarks.landmark[PIP_IDS[i]]
        # Hệ toạ độ ảnh: y nhỏ hơn nghĩa là cao hơn (giơ lên)
        if tip.y < pip.y - 0.02:   # trừ thêm chút margin
            fingers[i] = 1

    return sum(fingers), fingers


def main():
    ser = open_serial()

    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)

    cv2.namedWindow("Finger Counter Improved", cv2.WINDOW_NORMAL)
    cv2.resizeWindow("Finger Counter Improved", 900, 700)

    last_sent = -1

    with mp_hands.Hands(
        max_num_hands=1,
        min_detection_confidence=0.6,
        min_tracking_confidence=0.5
    ) as hands:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("Không lấy được frame từ camera.")
                break

            frame = cv2.flip(frame, 1)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            result = hands.process(rgb)

            fingers_count = 0
            fingers_detail = [0] * 5
            hand_label = "Unknown"

            if result.multi_hand_landmarks:
                # Lấy đúng cặp (landmarks, handedness)
                for lm, handedness in zip(result.multi_hand_landmarks,
                                          result.multi_handedness):
                    hand_label = handedness.classification[0].label  # 'Left'/'Right'

                    mp_draw.draw_landmarks(
                        frame,
                        lm,
                        mp_hands.HAND_CONNECTIONS,
                        mp_styles.get_default_hand_landmarks_style(),
                        mp_styles.get_default_hand_connections_style(),
                    )

                    fingers_count, fingers_detail = count_fingers(lm, hand_label)

            # Gửi sang Arduino khi số ngón thay đổi
            if fingers_count != last_sent:
                print(f"[{hand_label}] Fingers: {fingers_count}, detail={fingers_detail}")
                send_to_arduino(ser, fingers_count)
                last_sent = fingers_count

            # Hiển thị thông tin lên khung hình
            cv2.putText(
                frame,
                f"Hand: {hand_label}",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (255, 255, 0),
                2,
                cv2.LINE_AA,
            )
            cv2.putText(
                frame,
                f"Fingers: {fingers_count}",
                (10, 60),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 255, 0),
                2,
                cv2.LINE_AA,
            )
            cv2.putText(
                frame,
                f"[Thumb Index Middle Ring Pinky]: {fingers_detail}",
                (10, 95),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (0, 255, 255),
                2,
                cv2.LINE_AA,
            )

            cv2.imshow("Finger Counter Improved", frame)

            key = cv2.waitKey(1) & 0xFF
            if key == 27 or key == ord('q'):
                break

    cap.release()
    if ser is not None:
        ser.close()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
