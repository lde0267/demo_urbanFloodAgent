import os
import shutil
import re

# 1. 경로 설정
# raw 폴더 자체를 base_dir로 지정합니다.
base_dir = r"C:\dongun\rainfallAgent\data\DEM_seoul\raw"
output_dir = r"C:\dongun\rainfallAgent\data\DEM_seoul\merged_contours"

# 2. 한글 '구' 이름을 영문으로 매핑하는 딕셔너리
# 서울시 25개 구 목록을 미리 매핑해 둡니다.
district_map = {
    "강남구": "gangnam", "강동구": "gangdong", "강북구": "gangbuk", "강서구": "gangser",
    "관악구": "gwanak", "광진구": "gwangjin", "구로구": "guro", "금천구": "geumcheon",
    "노원구": "nowon", "도봉구": "dobong", "동대문구": "dongdaemun", "동작구": "dongjak",
    "마포구": "mapo", "서대문구": "seodaemun", "서초구": "seocho", "성동구": "seongdong",
    "성북구": "seongbuk", "송파구": "songpa", "양천구": "yangcheon", "영등포구": "yeongdeungpo",
    "용산구": "yongsan", "은평구": "eunpyeong", "종로구": "jongno", "중구": "junggu",
    "중랑구": "jungnang"
}

# 3. 통합 폴더 생성
os.makedirs(output_dir, exist_ok=True)

print("🚀 서울 전 지역 등고선 파일 수집 및 영문 이름 변경 작업을 시작합니다...")
copied_count = 0

# 4. raw 폴더 하위 전체 탐색
for root, dirs, files in os.walk(base_dir):
    # 결과물 출력 폴더가 포함되어 있다면 건너뜀
    if os.path.commonpath([root, output_dir]) == os.path.normpath(output_dir):
        continue
        
    for file in files:
        # N3L_F0010000 등고선 데이터 세트 필터링
        if file.startswith("N3L_F0010000"):
            
            # 현재 파일이 위치한 전체 경로에서 '구' 이름 추출하기
            # 예: '2MAP5000_SHP_서울_중랑구' 같은 폴더명이나 상위 경로에서 검색
            current_path = root.replace("\\", "/")
            district_eng = "unknown"
            
            for kr_name, eng_name in district_map.items():
                if kr_name in current_path:
                    district_eng = eng_name
                    break
            
            # 바로 위 부모 폴더 이름 (도엽 번호 추출용, 예: 37705053)
            folder_name = os.path.basename(root)
            
            # 새로운 영문 파일명 정의 (예: jungnang_37705053_N3L_F0010000.shp)
            new_file_name = f"{district_eng}_{folder_name}_{file}"
            
            src_path = os.path.join(root, file)
            dst_path = os.path.join(output_dir, new_file_name)
            
            try:
                shutil.copy2(src_path, dst_path)
                copied_count += 1
            except Exception as e:
                print(f"❌ 에러 발생 ({file}): {e}")

print("---")
print(f"🎉 작업이 모두 완료되었습니다! 총 {copied_count}개의 파일이 안전하게 통합되었습니다.")
print(f"📂 통합 저장 경로: {output_dir}")