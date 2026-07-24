import numpy as np
import matplotlib.pyplot as plt
from matplotlib import colors
import rasterio
from collections import deque

def simulate_bounded_flood_path(dem_path, seed_x, seed_y, water_depth=2.0, max_cells=1500):
    print(f"[{dem_path}] 데이터 읽는 중...")
    
    with rasterio.open(dem_path) as src:
        dem = src.read(1)
        nodata = src.nodata
        if nodata is not None:
            dem = np.ma.masked_equal(dem, nodata)
            
    rows, cols = dem.shape
    
    if not (0 <= seed_x < cols and 0 <= seed_y < rows):
        raise ValueError("입력 좌표가 DEM 범위를 벗어났습니다.")
        
    seed_elevation = dem[seed_y, seed_x]
    max_water_level = seed_elevation + water_depth
    
    # 침수 단계를 기록할 배열
    flood_steps = np.zeros((rows, cols), dtype=int)
    
    # 선형 큐 (Queue) 세팅
    queue = deque()
    queue.append((seed_y, seed_x, 1))
    flood_steps[seed_y, seed_x] = 1
    
    directions = [
        (-1, 0), (1, 0), (0, -1), (0, 1),
        (-1, -1), (-1, 1), (1, -1), (1, 1)
    ]
    
    flooded_count = 1
    max_step_reached = 1
    
    print("수량 한계치 내에서 단계별 확산 경로 추적 중...")
    while queue and flooded_count < max_cells:
        r, c, current_step = queue.popleft()
        
        for dr, dc in directions:
            nr, nc = r + dr, c + dc
            
            if 0 <= nr < rows and 0 <= nc < cols:
                if flood_steps[nr, nc] == 0 and not np.ma.is_masked(dem[nr, nc]):
                    if dem[nr, nc] <= max_water_level:
                        next_step = current_step + 1
                        flood_steps[nr, nc] = next_step
                        flooded_count += 1
                        max_step_reached = max(max_step_reached, next_step)
                        queue.append((nr, nc, next_step))
                        
                        if flooded_count >= max_cells:
                            break
                            
    print(f"분석 완료. 총 침수 면적: {flooded_count} 픽셀, 최대 {max_step_reached} 단계")
    
    # ---------------------------------------------------------
    # [가독성 개선] 시각화 (Visualization) 
    # ---------------------------------------------------------
    fig, ax = plt.subplots(figsize=(11, 9))
    
    # 1. 배경 지형 (Terrain)을 더 밝고 선명하게 출력
    # cmap을 'bone'이나 'light_source' 같은 느낌의 'gray'로 바꾸고, alpha를 0.95로 주어 지형을 뚜렷이 봅니다.
    im_dem = ax.imshow(dem, cmap='gray', alpha=0.95)
    
    # 2. 단계별 확산 레이어의 투명도(alpha) 조절 및 은은한 컬러맵(jet 대신 부드러운 YlOrRd 등) 선택
    # 0값(안 잠긴 곳)은 완벽히 투명 처리합니다.
    masked_steps = np.ma.masked_equal(flood_steps, 0)
    
    # 'cool' 또는 'YlOrRd'(노랑->빨강) 같은 밝고 대비가 좋은 은은한 컬러맵을 쓰고, 
    # alpha를 0.45 정도로 확 낮추어 아래 지형의 등고선과 건물선이 다 비치게 만듭니다.
    im_flood = ax.imshow(masked_steps, cmap='cool', alpha=0.2)
    
    # 3. 침수 구역의 '경계선(Contour)'을 실선으로 얇게 그려 지형 위의 범위를 더 또렷하게 만듭니다.
    # 이진 침수 구역(0과 1)의 경계를 따서 지형 위에 오버레이합니다.
    binary_flood = (flood_steps > 0).astype(int)
    ax.contour(binary_flood, colors='blue', linewidths=0.8, extent=grid_extent_calc(grid_extent=None, shape=dem.shape))
    
    # 4. 컬러바 추가
    cbar = plt.colorbar(im_flood, shrink=0.7)
    cbar.set_label('Propagation Steps (Cool Colors: Early -> Warm/Pink: Late)', fontsize=11)
    
    # 5. 시작점 표시
    ax.plot(seed_x, seed_y, marker='*', color='yellow', markeredgecolor='black', markersize=15, label='Overflow Point')
    
    plt.title(f"Bounded Overflow Path (Max: {max_cells} px)\nAt (X:{seed_x}, Y:{seed_y})", fontsize=13)
    ax.legend(loc='upper right')
    
    # 시작 좌표 주변부로 자동 줌인
    padding = 60
    ax.set_xlim(max(0, seed_x - padding), min(cols, seed_x + padding))
    ax.set_ylim(min(rows, seed_y + padding), max(0, seed_y - padding))
    
    plt.show()

# extent 자동 계산을 돕는 보조 함수
def grid_extent_calc(grid_extent, shape):
    if grid_extent is not None:
        return grid_extent
    return [0, shape[1], shape[0], 0]

if __name__ == "__main__":
    FILE_PATH = r'C:\dongun\rainfallAgent\data\DEM_seoul\37608\37608.img'
    SEED_X, SEED_Y = 107, 250
    WATER_DEPTH = 3.0 
    MAX_VOLUME_LIMIT = 500
    
    simulate_bounded_flood_path(FILE_PATH, SEED_X, SEED_Y, WATER_DEPTH, MAX_VOLUME_LIMIT)