import tkinter as tk
from tkinter import font, filedialog
import cv2
import numpy as np
from PIL import Image, ImageTk
import os
import datetime
import winsound
import json

class KioskApp:
    def __init__(self, window):
        self.window = window
        self.window.title("작품 촬영 키오스크")
        # 창 크기 조절 가능하게 변경 (전체화면 해제, 최대화 상태로 시작)
        self.window.state('zoomed')
        self.window.configure(bg='black')

        # ESC키를 누르면 종료되도록 설정 (관리자용)
        self.window.bind('<Escape>', lambda e: self.window.destroy())

        # 기본 설정 불러오기 (설정 파일 사용)
        self.config_file = os.path.join(os.getcwd(), 'config.json')
        self.save_base_dir, self.project_name, self.cam_settings, self.student_data = self.load_config()

        # 폰트 설정
        self.default_font = font.Font(family="Malgun Gothic", size=30, weight="bold")
        self.success_font = font.Font(family="Malgun Gothic", size=40, weight="bold")
        self.history_font = font.Font(family="Malgun Gothic", size=20, weight="bold")
        self.input_font = font.Font(family="Malgun Gothic", size=25, weight="bold")

        # 최근 촬영 히스토리 (최대 5명)
        self.recent_history = []

        # 플래시 효과용 변수
        self.flash_alpha = 0  

        # UI 레이아웃
        self.setup_ui()

        # 카메라 설정
        self.setup_camera()

        # 업데이트 루프 시작
        self.update_frame()

    def load_config(self):
        saved_path, proj_name = os.getcwd(), "기본수업"
        cam_settings = {'flip_h': False, 'flip_v': False, 'rotate': 0}
        
        # 기본 학생 명단 (없을 경우 1~24번 빈 명단)
        student_data = {str(i): f"학생{i}" for i in range(1, 26)}
        
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    
                    p = config.get('save_base_dir', '')
                    if os.path.exists(p): saved_path = p
                    
                    n = config.get('project_name', "기본수업")
                    if n.strip(): proj_name = n.strip()
                    
                    # 카메라 설정 불러오기
                    loaded_cam = config.get('cam_settings', {})
                    cam_settings['flip_h'] = loaded_cam.get('flip_h', False)
                    cam_settings['flip_v'] = loaded_cam.get('flip_v', False)
                    cam_settings['rotate'] = loaded_cam.get('rotate', 0)
                    cam_settings['cam_idx'] = loaded_cam.get('cam_idx', 0) # 추가된 카메라 인덱스
                    
                    # 학생 명단 불러오기
                    loaded_students = config.get('student_data', {})
                    if loaded_students:
                        student_data = loaded_students
        except:
            pass
        return saved_path, proj_name, cam_settings, student_data

    def save_config(self, *args):
        current_proj_name = self.project_name
        if hasattr(self, 'project_entry') and self.project_entry is not None:
             val = self.project_entry.get().strip()
             if val:
                 current_proj_name = val
                 self.project_name = val
                 
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump({
                    'save_base_dir': self.save_base_dir,
                    'project_name': current_proj_name,
                    'cam_settings': self.cam_settings,
                    'student_data': getattr(self, 'student_data', {})
                }, f, ensure_ascii=False, indent=4)
        except Exception as e:
            print(f"설정 저장 실패: {e}")

    def setup_ui(self):
        # 상단 여백 및 상태 표시 바 영역
        top_frame = tk.Frame(self.window, height=40, bg='black')
        top_frame.pack(fill=tk.X, padx=20, pady=10)

        # 상태 표시 바 (좌측 1)
        self.status_label = tk.Label(top_frame, text="🔴 카메라 연결 안됨", 
                                     font=font.Font(family="Malgun Gothic", size=20, weight="bold"), 
                                     fg='red', bg='black')
        self.status_label.pack(side=tk.LEFT)

        # 저장 경로 표시 줄 (좌측 2)
        self.save_dir_label = tk.Label(top_frame, text=f"📁 저장 폴더: {self.save_base_dir}", 
                                     font=font.Font(family="Malgun Gothic", size=15), 
                                     fg='lightgray', bg='black')
        self.save_dir_label.pack(side=tk.LEFT, padx=10)

        # 수업명 입력 (좌측 3)
        proj_frame = tk.Frame(top_frame, bg='black')
        proj_frame.pack(side=tk.LEFT, padx=20)
        
        tk.Label(proj_frame, text="📂 수업명: ", font=font.Font(family="Malgun Gothic", size=15, weight="bold"), 
                 fg='yellow', bg='black').pack(side=tk.LEFT)
        self.project_entry = tk.Entry(proj_frame, font=font.Font(family="Malgun Gothic", size=15, weight="bold"), 
                                      width=15, justify='center')
        self.project_entry.insert(0, self.project_name)
        self.project_entry.pack(side=tk.LEFT)
        # 내용이 바뀔 때마다 자동 저장되도록 설정 (포커스 잃거나, 입력할 때 1초 뒤 등)
        self.project_entry.bind('<FocusOut>', self.save_config)
        self.project_entry.bind('<Return>', lambda e: [self.save_config(), self.barcode_entry.focus_set()])

        # 메뉴 버튼 (우측)
        btn_font = font.Font(family="Malgun Gothic", size=13, weight="bold")
        exit_btn = tk.Button(top_frame, text="종료", font=btn_font, bg='#ff4444', fg='white', 
                             command=self.window.destroy, padx=8, pady=5, cursor="hand2")
        exit_btn.pack(side=tk.RIGHT, padx=3)
        
        help_btn = tk.Button(top_frame, text="❓ 도움말", font=btn_font, bg='#22aaff', fg='white', 
                             command=self.show_help_guide, padx=8, pady=5, cursor="hand2")
        help_btn.pack(side=tk.RIGHT, padx=3)

        edit_student_btn = tk.Button(top_frame, text="📝 명단세팅", font=btn_font, bg='#aa44aa', fg='white', 
                                  command=self.open_student_editor_ui, padx=8, pady=5, cursor="hand2")
        edit_student_btn.pack(side=tk.RIGHT, padx=3)

        reconnect_btn = tk.Button(top_frame, text="카메라연결", font=btn_font, bg='#4444ff', fg='white', 
                                  command=self.manual_reconnect, padx=8, pady=5, cursor="hand2")
        reconnect_btn.pack(side=tk.RIGHT, padx=3)
        
        change_cam_btn = tk.Button(top_frame, text="📷 캠 변경", font=btn_font, bg='#ff66cc', fg='white', 
                                  command=self.cycle_camera, padx=8, pady=5, cursor="hand2")
        change_cam_btn.pack(side=tk.RIGHT, padx=3)
        
        change_dir_btn = tk.Button(top_frame, text="📁 경로수정", font=btn_font, bg='#44aa44', fg='white', 
                                  command=self.change_save_dir, padx=8, pady=5, cursor="hand2")
        change_dir_btn.pack(side=tk.RIGHT, padx=3)

        open_dir_btn = tk.Button(top_frame, text="📂 폴더열기", font=btn_font, bg='#d4af37', fg='black', 
                                  command=self.open_save_dir, padx=8, pady=5, cursor="hand2")
        open_dir_btn.pack(side=tk.RIGHT, padx=3)

        # 하단 조작 패널을 먼저 pack() 해야 화면 밑으로 밀리지 않고 자리를 확보합니다.
        bottom_frame = tk.Frame(self.window, bg='#111111', pady=15)
        bottom_frame.pack(side=tk.BOTTOM, fill=tk.X)
        
        # 만든이 워터마크 (우측 하단 끝)
        watermark_label = tk.Label(bottom_frame, text="만든이 현승쌤", font=("Malgun Gothic", 12), fg='gray', bg='#111111')
        watermark_label.pack(side=tk.RIGHT, anchor="se", padx=20, pady=10)

        # 상태 및 촬영 결과 안내 라벨
        self.message_label = tk.Label(bottom_frame, text="작품을 화면에 맞추고 촬영버튼을 누르세요.", 
                                      font=self.default_font, fg='white', bg='#111111', pady=10)
        self.message_label.pack(fill=tk.X)

        # 카메라 회전/반전 컨트롤 패널
        cam_ctrl_frame = tk.Frame(bottom_frame, bg='#111111')
        cam_ctrl_frame.pack(pady=(0, 5))
        
        ctrl_font = font.Font(family="Malgun Gothic", size=13)
        btn_flip_h = tk.Button(cam_ctrl_frame, text="◀▶ 좌우반전", font=ctrl_font, bg='#555', fg='white', 
                              command=self.toggle_flip_h, cursor="hand2")
        btn_flip_h.pack(side=tk.LEFT, padx=5)
        
        btn_flip_v = tk.Button(cam_ctrl_frame, text="▲▼ 상하반전", font=ctrl_font, bg='#555', fg='white', 
                              command=self.toggle_flip_v, cursor="hand2")
        btn_flip_v.pack(side=tk.LEFT, padx=5)

        btn_rotate = tk.Button(cam_ctrl_frame, text="🔄 90도 회전", font=ctrl_font, bg='#555', fg='white', 
                              command=self.toggle_rotate, cursor="hand2")
        btn_rotate.pack(side=tk.LEFT, padx=5)

        # 입력 컨트롤 영역
        input_frame = tk.Frame(bottom_frame, bg='#111111')
        input_frame.pack(pady=(0, 10))
        
        tk.Label(input_frame, text="번호(원하는 파일명) 입력: ", font=self.input_font, fg='white', bg='#111111').pack(side=tk.LEFT, padx=5)
        
        # 학번 입력 엔트리
        self.barcode_entry = tk.Entry(input_frame, font=self.input_font, width=15, justify='center')
        self.barcode_entry.pack(side=tk.LEFT, padx=10)
        self.barcode_entry.bind('<Return>', lambda e: self.on_manual_capture())
        
        # 수동 촬영 버튼
        capture_btn = tk.Button(input_frame, text="📸 수동 촬영", font=self.input_font, bg='#ff8800', fg='white',
                                command=self.on_manual_capture, padx=20, pady=5, cursor="hand2")
        capture_btn.pack(side=tk.LEFT, padx=15)

        # 카메라 화면이 표시될 라벨 (중앙 남는 공간 전체 차지)
        self.video_label = tk.Label(self.window, bg='black')
        self.video_label.pack(expand=True)

        # 우측 하단 히스토리 패널
        self.history_frame = tk.Frame(self.window, bg='#222222', bd=2, relief=tk.RIDGE)
        # 히스토리 패널의 위치(rely)를 약간 위로 올려서 하단 패널과 겹치지 않게 조정
        self.history_frame.place(relx=0.98, rely=0.85, anchor="se", width=300, height=250)
        
        history_title = tk.Label(self.history_frame, text="📸 최근 촬영 완료", font=btn_font, fg='white', bg='#222222')
        history_title.pack(pady=5)
        
        self.history_labels = []
        for _ in range(5):
            lbl = tk.Label(self.history_frame, text="", font=self.history_font, fg='lightgreen', bg='#222222', anchor="w", padx=10)
            lbl.pack(fill=tk.X, pady=2)
            self.history_labels.append(lbl)

        # 포커스 유지 루프 시작
        self.keep_focus()

    def update_history_ui(self):
        # 최신 순으로 최대 5개 표시
        for i, lbl in enumerate(self.history_labels):
            if i < len(self.recent_history):
                lbl.configure(text=f"✔ {self.recent_history[i]}")
            else:
                lbl.configure(text="")

    def trigger_flash(self):
        # 플래시 알파값(불투명도 조절용 가상 변수) 설정 (255: 완전 하양)
        self.flash_alpha = 255

    def keep_focus(self):
        # 마우스로 다른 곳을 클릭하더라도 주기적으로 엔트리 창으로 포커스 복귀 (스캐너 대비)
        current_focus = self.window.focus_get()
        
        # 1. 수업명을 입력 중일 때는 뺏지 않음
        if hasattr(self, 'project_entry') and current_focus == self.project_entry:
            pass 
        # 2. 학생 명단 편집기(Toplevel)가 떠 있을 때는 뺏지 않음
        elif hasattr(self, 'editor_window') and self.editor_window is not None and self.editor_window.winfo_exists():
            pass
        elif current_focus != self.barcode_entry:
            self.barcode_entry.focus_set()
            
        self.window.after(500, self.keep_focus)

    def update_status(self, connected):
        if connected:
            self.status_label.configure(text="🟢 카메라 연결됨", fg='lightgreen')
        else:
            self.status_label.configure(text="🔴 카메라 끊김/에러", fg='red')

    def manual_reconnect(self):
        print("사용자 요청으로 카메라 재연결 시도...")
        
        # 재연결 처리 중 마우스 커서를 모래시계(로딩)로 변경
        self.window.config(cursor="wait")
        self.status_label.configure(text="⏳ 카메라 찾는 중...", fg='yellow')
        self.window.update() # 변경된 UI 즉시 반영
        
        self.setup_camera()
        
        # 재연결 로직이 끝나면 마우스 커서 기본값으로 복구
        self.window.config(cursor="")

    def change_save_dir(self):
        # 폴더 선택 창 열기
        selected_dir = filedialog.askdirectory(title="사진이 저장될 기본 폴더를 선택하세요", initialdir=self.save_base_dir)
        if selected_dir:
            self.save_base_dir = selected_dir
            self.save_dir_label.configure(text=f"📁 저장 폴더: {self.save_base_dir}")
            self.save_config() # 설정 파일에 저장
            # 포커스가 다이얼로그로 갔을 테니 엔트리로 복구
            self.barcode_entry.focus_set()

    def open_save_dir(self):
        try:
            self.save_config() # 열기 전에 폴더 이름 확실하게 최신 값으로 저장/업데이트
            
            # 오늘 날짜 + 수업명 폴더가 있는지 확인하고, 있으면 거기를 엽니다
            today_str = datetime.datetime.now().strftime("%Y-%m-%d")
            
            target_dir = self.save_base_dir
            date_dir = os.path.join(target_dir, today_str)
            
            if os.path.exists(date_dir):
                target_dir = date_dir
                
                # 수업명 폴더까지 있는지 체크
                proj_name = self.project_name
                proj_dir = os.path.join(date_dir, proj_name)
                
                if os.path.exists(proj_dir):
                    target_dir = proj_dir
            
            os.startfile(target_dir) # 윈도우 탐색기로 열기
        except Exception as e:
            print(f"폴더 열기 실패: {e}")



    # ===== 도움말 안내서 =====
    def show_help_guide(self):
        guide = tk.Toplevel(self.window)
        guide.title("❓ 작품촬영기 사용 가이드")
        guide.geometry("600x750")
        guide.configure(bg='#ffffff')
        
        title_font = ("Malgun Gothic", 16, "bold")
        text_font = ("Malgun Gothic", 12)
        
        tk.Label(guide, text="📷 작품촬영기 핵심 사용법", font=("Malgun Gothic", 20, "bold"), bg='#ffffff', fg='#0044aa').pack(pady=15)
        
        info_text = (
            "1️⃣ 학생 명단 세팅하기 (최초 1회)\n"
            "상단의 [📝 학생 명단 입력] 버튼을 누르고, 나이스나 엑셀 명단을 그대로 복사해서 붙여넣습니다.\n"
            "이름을 저장해두면 영구적으로 기억하므로 매번 할 필요가 없습니다!\n\n"
            
            "2️⃣ 촬영 준비 및 수업명 입력\n"
            "상단의 빈칸에 [수업명]을 적습니다. (예: 수채화_풍경화)\n"
            "사진들은 '지정된_폴더/오늘날짜/수업명' 안에 예쁘게 정리됩니다.\n\n"
            
            "3️⃣ ✨ 사진 찍기 (가장 중요) ✨\n"
            "아래쪽 '번호입력' 칸에 학생 번호(예: 1)를 치고 [수동 촬영] (또는 엔터키)를 누릅니다!\n"
            "등록된 이름표를 찾아 '1_홍길동.jpg'로 찰칵! 자동 저장됩니다.\n\n"
            
            "❗ 중복 파일명 처리 (덮어쓰기 방지)\n"
            "이미 같은 이름의 사진이 폴더에 있다면 기존 사진을 지우지 않고,\n"
            "'1_홍길동(1).jpg', '(2).jpg' 처럼 번호를 매겨서 안전하게 누적 저장합니다.\n\n"
            
            "💡 자유 이름 꿀팁\n"
            "번호 대신 '전시회작품' 처럼 글자를 치고 촬영하면, 그 제목 그대로 저장됩니다.\n\n"
            
            "📷 카메라 화면이 안 나오거나 이상할 때\n"
            "• 상단 [📷 카메라 변경] 버튼: 노트북 웹캠, 실물화상기 등을 번갈아가며 띄워줍니다.\n"
            "• 하단 [반전/회전] 버튼: 실물화상기가 거꾸로 달려있어도 클릭 한방에 똑바로 돌려줍니다."
        )
        
        lbl = tk.Label(guide, text=info_text, font=text_font, bg='#ffffff', justify='left', anchor='w', wraplength=540)
        lbl.pack(padx=30, pady=10, fill=tk.BOTH)
        
        tk.Button(guide, text="확인 및 닫기", font=title_font, bg='#333333', fg='white', 
                  command=guide.destroy, pady=10).pack(fill=tk.X, padx=30, pady=20)

    # ===== 명단 수정기 =====
    def open_student_editor_ui(self):
        self.editor_window = tk.Toplevel(self.window)
        self.editor_window.title("📝 학생 명단 엑셀 입력기")
        self.editor_window.geometry("650x700")
        self.editor_window.configure(bg='#f0f0f0')
        self.editor_window.grab_set()  # 다른 창 클릭 방지
        
        lbl_text = (
            "[번호] [이름] 형식으로 엑셀 또는 한글(HWP)에서 복사하여 붙여넣으세요.\n\n"
            "[ 가로 복사 예시 (엑셀) ]               [ 세로 복사 예시 (한글 표) ]\n"
            "1 홍길동                                1\n"
            "2 김철수                                홍길동\n"
            "...                                         2\n"
            "                                           김철수\n"
        )
        lbl = tk.Label(self.editor_window, text=lbl_text, font=("Malgun Gothic", 12), 
                       bg='#f0f0f0', justify='left', anchor='w')
        lbl.pack(pady=10, padx=20, fill=tk.X)
        
        # 텍스트 에어리어 생성
        text_area = tk.Text(self.editor_window, font=("Malgun Gothic", 13), width=40, height=15)
        text_area.pack(pady=10, padx=20, fill=tk.BOTH, expand=True)
        
        # 기존 명단을 텍스트 창에 채워넣기 (번호 순 정렬)
        try:
            # 설정 파일에서 '1' 과 '01' 이 중복 저장된 경우를 대비해 중복 제거 후 보여줌
            unique_students = {}
            for k, v in self.student_data.items():
                if k.isdigit():
                    clean_k = str(int(k)) # 무조건 01 -> 1 변환
                else:
                    clean_k = k
                # 중복시 덮어쓰거나 무시 (어차피 동일한 이름일 확률 높음)
                unique_students[clean_k] = v
            
            sorted_keys = sorted(unique_students.keys(), key=lambda x: int(x) if x.isdigit() else 999)
            existing_text = "\n".join([f"{k} {unique_students[k]}" for k in sorted_keys])
            text_area.insert(tk.END, existing_text)
        except Exception:
            pass

        def on_save():
            content = text_area.get(1.0, tk.END).strip()
            new_data = {}
            lines = [line.strip() for line in content.split('\n') if line.strip()]
            i = 0
            while i < len(lines):
                line = lines[i]
                parts = line.split(maxsplit=1) # 첫 번째 띄어쓰기 기준으로 나눔
                
                # 케이스 1: "1 강민경" 처럼 한 줄에 번호와 이름이 같이 있는 경우 (엑셀 가로 복사 등)
                if len(parts) == 2:
                    num_str, name = parts
                    # 숫자 필터링 후 0으로 시작하면 앞자리 0 제거
                    clean_num = "".join(filter(str.isdigit, num_str))
                    if clean_num:
                        canonical_num = str(int(clean_num))
                        new_data[canonical_num] = name
                    i += 1
                    
                # 케이스 2: 한글(HWP) 표 등에서 세로로 복사되어 "1\n강민경" 처럼 두 줄로 나뉜 경우
                elif len(parts) == 1:
                    if i + 1 < len(lines):
                        num_str = line
                        name = lines[i+1]
                        clean_num = "".join(filter(str.isdigit, num_str))
                        if clean_num:
                            canonical_num = str(int(clean_num))
                            new_data[canonical_num] = name
                        i += 2 # 두 줄을 소모했으므로 2칸 전진
                    else:
                        i += 1
                else:
                    i += 1
            if new_data:
                self.student_data = new_data
                self.save_config()
                self.editor_window.destroy()
                self.editor_window = None
                self.show_success_message("시스템", "명단이 성공적으로 업데이트되었습니다!")
                # 에디터가 닫히면 다시 바코드 창으로 포커스
                self.barcode_entry.focus_set()
            else:
                pass

        btn_save = tk.Button(self.editor_window, text="💾 변환 및 저장하고 닫기", font=("Malgun Gothic", 16, "bold"), 
                             bg='#44aa44', fg='white', command=on_save, pady=10)
        btn_save.pack(fill=tk.X, padx=20, pady=10)

    # ===== 카메라 회전/반전 컨트롤 함수 =====
    def toggle_flip_h(self):
        self.cam_settings['flip_h'] = not self.cam_settings['flip_h']
        self.save_config()

    def toggle_flip_v(self):
        self.cam_settings['flip_v'] = not self.cam_settings['flip_v']
        self.save_config()

    def toggle_rotate(self):
        self.cam_settings['rotate'] = (self.cam_settings['rotate'] + 90) % 360
        self.save_config()

    def setup_camera(self):
        if hasattr(self, 'cap') and self.cap is not None:
            self.cap.release()

        self.cap = None
        self.current_frame = None
        self.reconnect_cooldown = 0
        
        # 선호하는 카메라 인덱스부터 최우선으로 시도하고, 안되면 0,1,2,3 순서로  fallback
        preferred_idx = self.cam_settings.get('cam_idx', 0)
        indices_to_try = [preferred_idx] + [i for i in range(4) if i != preferred_idx]
        
        for idx in indices_to_try:
            print(f"카메라 인덱스 {idx}번 검색 중...")
            cap = cv2.VideoCapture(idx)
            if cap is not None and cap.isOpened():
                try:
                    # 기본 해상도로 먼저 프레임을 읽어봄 (예: 640x480)
                    # 일부 실물화상기가 고해상도 설정 시 오류나는 것을 방지
                    ret, test_frame = cap.read()

                    if ret and test_frame is not None and test_frame.size > 0:
                        self.cap = cap
                        self.cam_settings['cam_idx'] = idx # 성공한 인덱스 저장
                        print(f"!!! 카메라 자동 찾기 성공 !!! (최종 연결된 번호: {idx}번)")
                        self.update_status(True)
                        break
                    else:
                        print(f"카메라 {idx}번 장치 열림 but 화면 읽기 실패.")
                        cap.release()
                except Exception as e:
                    print(f"카메라 {idx}번 읽기 에러: {e}")
                    cap.release()
            else:
                if cap:
                    cap.release()
        
        if self.cap is not None:
             print(f"최종 적용된 해상도: {int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))} x {int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))}")
             self.update_status(True)
        else:
            print("오류: 연결된 카메라를 찾지 못했습니다! USB 연결을 다시 확인해주세요.")
            self.update_status(False)

    def cycle_camera(self):
        # 0 -> 1 -> 2 -> 0 순회
        current_idx = self.cam_settings.get('cam_idx', 0)
        next_idx = (current_idx + 1) % 3
        print(f"사용자 요청으로 {next_idx}번 카메라로 변경 시도...")
        self.cam_settings['cam_idx'] = next_idx
        self.save_config()
        
        self.window.config(cursor="wait")
        self.window.update()
        
        self.setup_camera()
        
        self.window.config(cursor="")

    def update_frame(self):
        # 카메라가 연결되어 있지 않은 경우 재연결 시도
        if self.cap is None or not self.cap.isOpened():
            self.update_status(False)
            if self.reconnect_cooldown <= 0:
                print("카메라 연결이 끊어졌습니다. 재연결을 시도합니다...")
                self.setup_camera()
                # 30번(약 1초) 프레임 대기 후 다시 시도
                self.reconnect_cooldown = 30 
            else:
                self.reconnect_cooldown -= 1
            
            self.window.after(30, self.update_frame)
            return

        try:
            ret, frame = self.cap.read()
            if ret and frame is not None:
                self.current_frame = frame
                cv_img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                
                # 선택된 화면 변환 적용 (반전/회전)
                if self.cam_settings['flip_h']:
                    cv_img = cv2.flip(cv_img, 1) # 좌우 반전
                if self.cam_settings['flip_v']:
                    cv_img = cv2.flip(cv_img, 0) # 상하 반전
                
                # 회전 (cv2.rotate는 90, 180, 270을 지원)
                rot = self.cam_settings['rotate']
                if rot == 90:
                    cv_img = cv2.rotate(cv_img, cv2.ROTATE_90_CLOCKWISE)
                elif rot == 180:
                    cv_img = cv2.rotate(cv_img, cv2.ROTATE_180)
                elif rot == 270:
                    cv_img = cv2.rotate(cv_img, cv2.ROTATE_90_COUNTERCLOCKWISE)

                # 사진 촬영 시 화면 플래시 이펙트 적용
                if self.flash_alpha > 0:
                    ch, cw, _ = cv_img.shape
                    overlay = cv_img.copy()
                    cv2.rectangle(overlay, (0, 0), (cw, ch), (255, 255, 255), -1)
                    cv2.addWeighted(overlay, self.flash_alpha / 255.0, cv_img, 1 - (self.flash_alpha / 255.0), 0, cv_img)
                    self.flash_alpha -= 25
                    if self.flash_alpha < 0: self.flash_alpha = 0
                
                # Tkinter 창 크기에 맞게 리사이징 (윈도우 크기 감안)
                screen_width = self.window.winfo_width()
                screen_height = self.window.winfo_height()
                
                if screen_height <= 1:
                    screen_width, screen_height = 1920, 1080
                    
                target_height = screen_height - 320
                if target_height > 0:
                    h, w, _ = cv_img.shape
                    ratio = target_height / h
                    target_width = int(w * ratio)
                    
                    cv_img_resized = cv2.resize(cv_img, (target_width, target_height), interpolation=cv2.INTER_AREA)
                    
                    pil_img = Image.fromarray(cv_img_resized)
                    imgtk = ImageTk.PhotoImage(image=pil_img)
                    
                    self.video_label.imgtk = imgtk
                    self.video_label.configure(image=imgtk)
            else:
                # 프레임을 읽어오지 못했다면(선이 뽑혔다면) 연결 해제 처리
                print("카메라 프레임 수신 실패. 리셋합니다.")
                self.cap.release()
                self.cap = None
                self.current_frame = None
                self.update_status(False)
                
        except Exception as e:
            print(f"카메라 화면 읽기 중 오류 발생: {e}")
            if self.cap is not None:
                self.cap.release()
            self.cap = None
            self.current_frame = None
            self.update_status(False)

        # 30ms 마다 반복 호출 (약 33fps)
        self.window.after(30, self.update_frame)

    def on_manual_capture(self):
        # Entry에서 값 가져오기
        raw_input = self.barcode_entry.get().strip()
        if not raw_input:
            self.barcode_entry.focus_set()
            return
            
        # 순수한 숫자로만 이루어져 있는지 체크 (바코드 스캐너의 문법 또는 수동 학번 입력)
        cleaned_digits = "".join(filter(str.isdigit, raw_input))
        
        # 입력된 값에 숫자 외의 문자(한글/영어 등)가 포함된 경우 '자유 파일명' 모드로 간주
        if len(cleaned_digits) != len(raw_input):
            # 문자가 포함됨 -> 입력한 글씨 그대로를 파일명으로 치부 (예: 전시회출품작)
            custom_name = raw_input
            self.capture_and_save(student_num="별도", student_name=custom_name)
        else:
            # 순수 숫자만 있음 -> 기존 학생 명단 매칭
            self.process_qr_input(cleaned_digits)
            
        # 완료 후 엔트리 비우기 및 포커스 복귀
        self.barcode_entry.delete(0, tk.END)
        self.barcode_entry.focus_set()

    def process_qr_input(self, student_num):
        if not student_num:
            return

        # '01' 같이 앞에 0이 붙어 들어올 경우, 딕셔너리에는 '1'로 통일되어 있으므로 처리
        lookup_num = student_num
        if lookup_num.isdigit():
            lookup_num = str(int(lookup_num))

        if lookup_num in self.student_data:
            student_name = self.student_data[lookup_num]
            # 사진에는 원래 입력된 번호(예: 01)를 유지할지(01_강민경), 
            # 딕셔너리 키(1_강민경)를 유지할지 결정. 여기서는 통일감을 위해 lookup_num 사용
            self.capture_and_save(lookup_num, student_name)
        else:
            self.show_error_message(f"오류: '{student_num}'번 학생을 찾을 수 없습니다!")

    def capture_and_save(self, student_num, student_name):
        if self.current_frame is not None:
            # 시각 파드백: 플래시 번쩍임 효과 적용 (업데이트 루프에서 렌더링됨)
            self.trigger_flash()
            
            # 알림음 재생: 더 명확한 카메라 셔터음 느낌 또는 확실한 비프음
            try:
                # 윈도우 명확한 비프음 (주파수, 지속시간 MS) -> 찰칵 소리 대용
                winsound.Beep(2000, 100) 
                winsound.Beep(1500, 150)
            except:
                pass

            # 오늘 날짜 + 수업명 폴더 생성 (이중 서브 다이렉토리)
            # 설정 값 저장 동기화를 위해 현재 입력창의 값을 가져옵니다
            self.save_config() 
            
            today_str = datetime.datetime.now().strftime("%Y-%m-%d")
            # 1. 날짜 폴더 경로
            date_dir = os.path.join(self.save_base_dir, today_str)
            
            # 2. 방금 텍스트창에 적힌 수업명 폴더 경로 (공백 제어 및 안전한 폴더명 처리용)
            # 윈도우에서 쓸 수 없는 특수문자는 치환
            safe_proj_name = "".join([c for c in self.project_name if c not in r'\/:*?"<>|'])
            if not safe_proj_name.strip(): safe_proj_name = "기본수업"
            
            save_dir = os.path.join(date_dir, safe_proj_name)
            
            if not os.path.exists(save_dir):
                os.makedirs(save_dir)

            if student_num == "별도":
                safe_name = "".join([c for c in student_name if c not in r'\/:*?"<>|'])
                base_filename = safe_name
            else:
                base_filename = f"{student_num}_{student_name}"
                
            save_path = os.path.join(save_dir, f"{base_filename}.jpg")
            
            # --- 파일 덮어쓰기 방지 (옵션 A: 자동 이름 변경 저장) ---
            counter = 1
            while os.path.exists(save_path):
                save_path = os.path.join(save_dir, f"{base_filename}({counter}).jpg")
                counter += 1

            
            # 저장 전 프레임에도 회전/반전 동일하게 적용
            save_frame = self.current_frame.copy()
            if self.cam_settings['flip_h']: save_frame = cv2.flip(save_frame, 1)
            if self.cam_settings['flip_v']: save_frame = cv2.flip(save_frame, 0)
            rot = self.cam_settings['rotate']
            if rot == 90:   save_frame = cv2.rotate(save_frame, cv2.ROTATE_90_CLOCKWISE)
            elif rot == 180: save_frame = cv2.rotate(save_frame, cv2.ROTATE_180)
            elif rot == 270: save_frame = cv2.rotate(save_frame, cv2.ROTATE_90_COUNTERCLOCKWISE)

            # 저장 (OpenCV의 imwrite는 경로에 한글이 포함되면 에러 없이 무시되는 버그가 있음)
            # 따라서 imencode와 numpy를 사용하여 우회 저장합니다.
            try:
                ret, img_encoded = cv2.imencode('.jpg', save_frame)
                if ret:
                    with open(save_path, mode='w+b') as f:
                        img_encoded.tofile(f)
                    print(f"[{save_path}] 저장 완료")
                else:
                    print(f"인코딩 실패: {save_path}")
            except Exception as e:
                print(f"파일 저장 중 에러 발생: {e}")
            
            # 최근 촬영 히스토리 추가 (제일 위에 오도록 insert)
            history_text = f"{student_name}" if student_num == "별도" else f"{student_num}번 {student_name}"
            self.recent_history.insert(0, history_text)
            if len(self.recent_history) > 5:
                self.recent_history.pop()
            self.update_history_ui()
            
            # 성공 메시지 표시
            self.show_success_message(student_num, student_name)

    def show_success_message(self, student_num, student_name):
        # 바코드 정보(학생 번호, 이름)를 명확하게 표출
        if student_num == "별도":
             success_text = f"✅ [ {student_name} ] - 저장 완료!"
        else:
             success_text = f"✅ [ {student_num}번 {student_name} ] 인식됨 - 저장 완료!"
             
        self.message_label.configure(text=success_text, font=self.success_font, fg='#00ff00')
        
        # 2초 후 기존 메시지로 복귀
        self.window.after(2000, self.reset_message)

    def show_error_message(self, error_text):
        self.message_label.configure(text=error_text, font=self.success_font, fg='red')
        # 2초 후 기존 메시지로 복귀
        self.window.after(2000, self.reset_message)

    def reset_message(self):
        self.message_label.configure(text="작품을 화면에 맞추고 촬영버튼을 누르세요.", font=self.default_font, fg='white')

    def __del__(self):
        if hasattr(self, 'cap') and self.cap is not None and self.cap.isOpened():
            self.cap.release()

if __name__ == "__main__":
    # Windows 환경에서 해상도 스케일링 무시하고 최대로 렌더링하기 위한 설정
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except:
        pass

    root = tk.Tk()
    app = KioskApp(root)
    root.mainloop()
