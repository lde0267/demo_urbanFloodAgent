import os
import glob
import geopandas as gpd
import pandas as pd

# 1. 경로 설정
input_dir = r"C:\dongun\rainfallAgent\data\DEM_seoul\merged_contours"
output_file = r"C:\dongun\rainfallAgent\data\DEM_seoul\seoul_contour.gpkg"

# 2. 폴더 내의 모든 .shp 파일 경로 가져오기
shp_files = glob.glob(os.path.join(input_dir, "*.shp"))
total_files = len(shp_files)

if total_files == 0:
    print("❌ 변환할 .shp 파일이 폴더에 없습니다. 경로를 확인하세요.")
    exit()

print(f"🚀 총 {total_files}개의 등고선 파일을 발견했습니다. 병합을 시작합니다...")

# 3. 파일들을 리스트로 빠르게 읽어오기
gdf_list = []
for idx, file_path in enumerate(shp_files, 1):
    file_name = os.path.basename(file_path)
    try:
        # engine='pyogrio'를 써서 고속 로딩
        gdf = gpd.read_file(file_path, engine='pyogrio')
        
        # 분석 편의를 위해 어떤 구/도역에서 온 데이터인지 파일명을 속성으로 기록
        gdf['origin_src'] = os.path.splitext(file_name)[0]
        
        gdf_list.append(gdf)
        if idx % 10 == 0 or idx == total_files:
            print(f" 📦 파일 읽는 중... ({idx}/{total_files})")
    except Exception as e:
        print(f"❌ {file_name} 읽기 실패: {e}")

print("🔄 데이터 결합 중 (Concat)...")
# 4. 하나의 거대한 GeoDataFrame으로 병합
merged_gdf = gpd.GeoDataFrame(pd.concat(gdf_list, ignore_index=True), crs=gdf_list[0].crs)

print(f"💾 파일 저장 중 ➔ {output_file}")
# 5. 최종 단일 GeoPackage 파일로 저장 (SHP보다 용량/속도면에서 우수)
merged_gdf.to_file(output_file, layer='seoul_contour', driver="GPKG", engine='pyogrio')

print("---")
print(f"🎉 병합 완료! 총 {len(merged_gdf)}개의 등고선 객체가 하나로 통합되었습니다.")