import cv2

def test_cameras():
    print("연결된 카메라를 찾는 중입니다...")
    available_cameras = []
    
    for i in range(5):
        cap = cv2.VideoCapture(i, cv2.CAP_DSHOW) # Windows에서는 CAP_DSHOW 백엔드가 안정적일 수 있습니다
        if cap is None or not cap.isOpened():
            cap = cv2.VideoCapture(i) # 기본 백엔드로도 시도
            
        if cap is not None and cap.isOpened():
            ret, frame = cap.read()
            if ret:
                print(f"카메라 {i}번: 정상 작동 확인 (해상도: {int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))}x{int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))})")
                available_cameras.append(i)
            else:
                print(f"카메라 {i}번: 장치는 인식되나 화면을 읽을 수 없음")
            cap.release()
            
    if not available_cameras:
        print("사용 가능한 카메라를 찾지 못했습니다. USB 연결 상태 및 다른 프로그램이 사용 중인지 확인해주세요.")
    else:
        print(f"\n사용 가능한 카메라 번호: {available_cameras}")
        print("main.py의 80번째 줄에 있는 cv2.VideoCapture(0)의 숫자를 위 번호 중 하나로 변경해보세요.")

if __name__ == "__main__":
    test_cameras()
