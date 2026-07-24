import numpy as np

# =====================================================================
# [중요] 최신 NumPy(2.x+) 환경에서 이전 버전 라이브러리(pysheds, scipy) 호환성 패치
# =====================================================================
# 1. 최신 np.isin 기반으로 작동하는 np.in1d 패치 정의
if not hasattr(np, 'in1d'):
    def in1d_patch(ar1, ar2, assume_unique=False, invert=False):
        return np.isin(np.ravel(ar1), ar2, assume_unique=assume_unique, invert=invert)
    np.in1d = in1d_patch

# 2. scipy 내부의 np.long 에러 방지를 위한 패치
if not hasattr(np, 'long'):
    np.long = int
# =====================================================================

# 호환성 패치 적용 후 라이브러리 로드
from pysheds.grid import Grid
import matplotlib.pyplot as plt
from matplotlib import colors

def analyze_water_flow(dem_path, threshold=1000):
    print(f"[{dem_path}] 분석을 시작합니다...")
    
    # 1. DEM 데이터 불러오기
    grid = Grid.from_raster(dem_path)
    dem = grid.read_raster(dem_path)
    
    # 2. 지형 평탄화
    print("지형 평탄화(Pit/Depression Filling) 진행 중...")
    pit_filled = grid.fill_pits(dem)
    flooded_dem = grid.fill_depressions(pit_filled)
    
    # 3. 흐름 방향(Flow Direction) 계산 - D8 알고리즘
    print("흐름 방향(Flow Direction) 계산 중...")
    dirmap = (64, 128, 1, 2, 4, 8, 16, 32)
    fdir = grid.flowdir(flooded_dem, dirmap=dirmap)
    
    # 4. 흐름 누적(Flow Accumulation) 계산 (여기서 발생하던 에러가 상단 패치로 완전히 해결됩니다)
    print("흐름 누적(Flow Accumulation) 계산 중...")
    acc = grid.accumulation(fdir, dirmap=dirmap)
    
    # 5. 물길 추출 (이진화)
    print(f"누적 임계값({threshold})을 기준으로 물길을 추출합니다...")
    stream_net = acc > threshold
    
    # 6. 결과 시각화
    fig, ax = plt.subplots(figsize=(10, 8))
    ax.imshow(dem, extent=grid.extent, cmap='gray', alpha=0.6)
    
    cmap_water = colors.ListedColormap(['none', 'blue'])
    ax.imshow(stream_net, extent=grid.extent, cmap=cmap_water, alpha=0.8)
    
    plt.title(f"Water Flow Analysis (Accumulation > {threshold})", fontsize=15)
    plt.xlabel("Longitude / X")
    plt.ylabel("Latitude / Y")
    plt.grid(False)
    plt.show()
    
    print("분석이 완료되었습니다.")
    return fdir, acc, stream_net

if __name__ == "__main__":
    # 파일 경로 및 임계값 설정
    FILE_PATH = r'C:\dongun\rainfallAgent\data\DEM_seoul\37608\37608.img' 
    ACC_THRESHOLD = 100
    
    flow_dir, flow_acc, stream_network = analyze_water_flow(FILE_PATH, ACC_THRESHOLD)