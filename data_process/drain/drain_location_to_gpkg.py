import sys
import pandas as pd
import geopandas as gpd
from shapely.geometry import Point
import os

# Windows 콘솔(cp949)에서 이모지 출력 시 깨지는 것을 방지
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

def load_csv(file_path='./data/drainpipe/5_drainpipe.csv'):
    """
    지정된 경로의 CSV 파일을 읽어 pandas DataFrame으로 반환합니다.
    """
    # 파일 존재 여부 확인 (에러 방지)
    if not os.path.exists(file_path):
        print(f"에러: 해당 경로에서 파일을 찾을 수 없습니다 ({file_path})")
        return None
    try:
        # CSV 파일 로드
        df = pd.read_csv(file_path, encoding='utf-8-sig')
        return df
    except Exception as e:
        print(f"파일을 읽는 중 오류가 발생했습니다: {e}")
        return None
    
def export_to_geopackage(df: pd.DataFrame, output_path: str = './data/drainpipe/5_drainpipe.gpkg') -> gpd.GeoDataFrame:
    """
    전처리된 DataFrame을 정제(컬럼 삭제 및 영문 변환)하고 
    공간 데이터인 GeoPackage 파일로 저장합니다.
    """
    print("🚀 GeoPackage 변환 파이프라인 시작...")
    
    # 원본 데이터 보호를 위해 복사본 사용
    processed_df = df.copy()

    # 1. 불필요한 한글 컬럼 삭제
    columns_to_drop = ['구분코드', '구분명', '통신상태', '위치']
    processed_df = processed_df.drop(columns=columns_to_drop, errors='ignore')

    # 2. 한글 컬럼명을 영문으로 매핑
    rename_dict = {
        '고유번호': 'station_id',
        '측정일자': 'measured_date',
        '측정수위': 'water_level'
    }
    processed_df = processed_df.rename(columns=rename_dict)

    # 필수 좌표 컬럼 존재 여부 확인
    if 'x_5179' not in processed_df.columns or 'y_5179' not in processed_df.columns:
        raise ValueError("데이터프레임에 'x_5179' 또는 'y_5179' 컬럼이 없습니다.")

    # 좌표가 없는 행은 점(Point) 생성이 불가능하므로 제외
    before = len(processed_df)
    processed_df = processed_df.dropna(subset=['x_5179', 'y_5179'])
    dropped = before - len(processed_df)
    if dropped:
        print(f"⚠️ 좌표가 없는 {dropped}건을 제외하고 변환합니다.")

    # 3. GeoDataFrame 변환 (성능 최적화를 위해 points_from_xy 사용)
    geometry = gpd.points_from_xy(processed_df['x_5179'], processed_df['y_5179'])
    gdf = gpd.GeoDataFrame(processed_df, geometry=geometry)

    # 좌표계(CRS) 지정: EPSG 5179
    gdf.set_crs(epsg=5179, inplace=True)

    # 4. 저장할 디렉토리 생성 (경로가 없을 경우 대비)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    # 5. GeoPackage로 저장
    gdf.to_file(output_path, driver='GPKG')
    
    print(f"✅ 변환 완료! GeoPackage 저장 위치: {output_path}")
    
    return gdf

if __name__ == "__main__":
    # 1. CSV 파일 불러오기 및 결측치 제거
    file_path = r'C:\dongun\rainfallAgent\data\drainpipe\sensor_metadata_2022.csv'
    df = load_csv(file_path)
    print(df)

    output_path = r'C:\dongun\rainfallAgent\data\drainpipe\sensor_metadata_2022.gpkg'
    result_gdf = export_to_geopackage(df, output_path=output_path)
    print(result_gdf.head())
