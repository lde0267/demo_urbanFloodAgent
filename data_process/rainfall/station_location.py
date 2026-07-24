import pandas as pd
import geopandas as gpd
from shapely.geometry import Point

# 1. CSV 파일 불러오기 및 결측치 제거
file_path = r'C:\dongun\rainfallAgent\data\station\current_active_stations.csv'
df = pd.read_csv(file_path)
df = df.dropna(subset=['위도', '경도'])

# 2. 컬럼명 변경 (지점 -> station_idx, 경도 -> lon, 위도 -> lat)
df = df.rename(columns={
    '지점': 'station_idx',
    '경도': 'longitude',
    '위도': 'latitude'
})

# 3. 위경도 데이터를 Shapely Point 객체로 변환
# 컬럼명이 바뀌었으므로 바뀐 이름(lon, lat)을 사용합니다.
geometry = [Point(xy) for xy in zip(df['longitude'], df['latitude'])]
gdf = gpd.GeoDataFrame(df, geometry=geometry, crs="EPSG:4326")

# 4. 물리적 연산을 위해 미터 단위 투영 좌표계(EPSG:5179)로 변환
gdf_5179 = gdf.to_crs("EPSG:5179")

# 5. 출력할 특정 컬럼만 선택 (변경된 컬럼명 사용)
export_gdf = gdf_5179[['station_idx', 'longitude', 'latitude', 'geometry']]

# 6. GeoPackage(.gpkg) 포맷으로 파일 저장
output_path = 'aws_stations_5179.gpkg'
export_gdf.to_file(output_path, driver='GPKG', layer='stations')

print("=== 성공적으로 컬럼명을 변경하고 내보냈습니다 ===")
print(f"파일 위치: {output_path}")
print(export_gdf.head())