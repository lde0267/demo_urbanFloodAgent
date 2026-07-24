import rasterio
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import colors  # 컬러맵 생성을 위해 추가

def view_dem_with_lowlands(file_path, threshold=20):
    """
    DEM 파일 경로를 입력받아 지형을 렌더링하고,
    특정 고도(threshold) 이하의 저지대를 파란색으로 칠해주는 함수
    """
    # 1. rasterio를 이용해 래스터 파일 열기
    with rasterio.open(file_path) as src:
        dem_data = src.read(1)
        
        print(f"데이터 크기 (행, 열): {dem_data.shape}")
        print(f"좌표계 (CRS): {src.crs}")
        
        # 2. NoData(결측치) 마스킹 처리
        nodata_value = src.nodata
        if nodata_value is not None:
            dem_data = np.ma.masked_equal(dem_data, nodata_value)
        else:
            dem_data = np.ma.masked_less(dem_data, -1000)

    # ---------------------------------------------------------
    # 3. 저지대(침수 취약지) 필터링 및 마스크 생성
    # ---------------------------------------------------------
    # 조건 1: 고도가 20(threshold) 이하일 것
    # 조건 2: NoData(바깥쪽 시커먼 여백)가 아닐 것
    # 이 두 조건을 만족하는 픽셀만 1(True), 나머지는 0(False)으로 만듭니다.
    lowland_mask = (dem_data <= threshold) & (~dem_data.mask)

    # ---------------------------------------------------------
    # 4. 데이터 시각화 (Matplotlib 오버레이 기법)
    # ---------------------------------------------------------
    fig, ax = plt.subplots(figsize=(10, 8))
    
    # [레이어 1] 배경 지형 렌더링
    # 파란색 오버레이가 잘 보이도록 배경은 흑백(gray)으로 처리합니다.
    img_base = ax.imshow(dem_data, cmap='gray', alpha=0.7)
    
    # [레이어 2] 저지대 파란색 덧칠하기
    # 0(조건 불만족)은 투명하게('none'), 1(저지대)은 파란색('blue')으로 칠합니다.
    cmap_water = colors.ListedColormap(['none', 'blue'])
    ax.imshow(lowland_mask, cmap=cmap_water, alpha=0.6)
    
    # 범례 및 라벨 추가
    cbar = plt.colorbar(img_base, ax=ax, shrink=0.8)
    cbar.set_label('Elevation (Meters)', fontsize=12)
    
    plt.title(f'DEM & Lowland Area (Elevation <= {threshold}m)', fontsize=15)
    plt.xlabel('Column (Pixels)')
    plt.ylabel('Row (Pixels)')
    
    plt.tight_layout()
    plt.show()

# ==========================================
# 실행 부분
# ==========================================
file_path = r'C:\dongun\rainfallAgent\data\DEM_seoul\37608\37608.img' 

# 고도 20m 이하를 파란색으로 칠하도록 함수 실행
view_dem_with_lowlands(file_path, threshold=10)