import cv2
import numpy as np
import os

def make_transparent_frame(input_path, output_path):
    print(f"Processing {input_path}...")
    # Load image with alpha channel
    img = cv2.imread(input_path, cv2.IMREAD_UNCHANGED)
    
    if img is None:
        print(f"Error loading {input_path}")
        return
        
    # If no alpha channel, add one
    if img.shape[2] == 3:
        img = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)
        
    h, w = img.shape[:2]
    
    # Define a central region to punch out (e.g., leaving a 15% border)
    border_x = int(w * 0.18)
    border_y = int(h * 0.18)
    
    # We want to make the center area transparent
    center_roi = img[border_y:h-border_y, border_x:w-border_x]
    
    # Create mask to make the center transparent.
    # Instead of a hard cut, you might want to blend or detect the white center.
    # Let's detect the "white" or empty center
    gray = cv2.cvtColor(img, cv2.COLOR_BGRA2GRAY)
    _, thresh = cv2.threshold(gray, 240, 255, cv2.THRESH_BINARY)
    
    # Find contours to find the central white holding area
    contours, _ = cv2.findContours(thresh, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    
    # find the largest contour that is NOT the outer edge
    img_area = h * w
    target_contour = None
    target_area = 0
    
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area > target_area and area < img_area * 0.9: # Exclude the entire image
            target_contour = cnt
            target_area = area
            
    if target_contour is not None and target_area > img_area * 0.2:
        # Draw the contour filled with 0 alpha
        mask = np.zeros((h, w), dtype=np.uint8)
        cv2.drawContours(mask, [target_contour], -1, 255, -1)
        
        # === 핵심 수정 1: 프레임이 카메라를 덮도록 구멍(투명 영역)을 축소 ===
        # 구멍이 너무 크면 카메라가 액자 안에서 놀거나 경계가 보입니다.
        # 침식(Erosion) 연산을 사용해 흰색 구멍 영역을 안쪽으로 3~5% 정도 깎아냅니다.
        erode_amount = int(w * 0.04) # 너비의 약 4%만큼 안쪽으로 프레임 테두리를 밀고 들어옴
        kernel = np.ones((erode_amount, erode_amount), np.uint8)
        mask = cv2.erode(mask, kernel, iterations=1)
        
        # Where mask is 255, set alpha to 0 (투명)
        img[mask == 255, 3] = 0
    else:
        # Fallback: Just cut out a strict rectangular center box
        # 구멍을 좀 더 좁게 파서 프레임이 넓게 덮이도록 (18% -> 20% 여백)
        border_x = int(w * 0.20)
        border_y = int(h * 0.20)
        img[border_y:h-border_y, border_x:w-border_x, 3] = 0
        
    # === 핵심 수정 2: 액자를 16:9 비율(1920x1080)로 생성해 고품질 유지 ===
    img = cv2.resize(img, (1920, 1080), interpolation=cv2.INTER_AREA)
        
    cv2.imwrite(output_path, img)
    print(f"Saved to {output_path}")

base_dir = r"C:\Users\user\.gemini\antigravity\brain\68f0c182-b577-43b0-9475-78938a87c96e"
dest_dir = r"C:\Users\user\scanner\frames"

os.makedirs(dest_dir, exist_ok=True)

make_transparent_frame(os.path.join(base_dir, "frame_concept_space_no_text_1773114361155.png"), os.path.join(dest_dir, "frame_01_space.png"))
make_transparent_frame(os.path.join(base_dir, "frame_concept_nature_1773114219631.png"), os.path.join(dest_dir, "frame_02_nature.png"))
make_transparent_frame(os.path.join(base_dir, "frame_concept_ocean_1773114242641.png"), os.path.join(dest_dir, "frame_03_ocean.png"))
make_transparent_frame(os.path.join(base_dir, "frame_concept_lego_solid_1773114688903.png"), os.path.join(dest_dir, "frame_04_lego.png"))
make_transparent_frame(os.path.join(base_dir, "frame_concept_rpg_school_refined_1773114876865.png"), os.path.join(dest_dir, "frame_05_rpg.png"))
