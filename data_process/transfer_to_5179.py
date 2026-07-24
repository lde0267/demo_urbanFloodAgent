import pandas as pd
from pyproj import Transformer

# 작성하신 모듈에서 load_csv 함수를 가져옵니다.
from data_process.drain.extract_meta_geocoding import load_csv 

def convert_4326_to_5179(row, transformer):
    """
    EPSG:4326(경도, 위도)을 EPSG:5179(X, Y)로 변환합니다.
    """
    # lat, lon 중 하나라도 결측치(NaN)면 변환하지 않고 비워둠
    if pd.isna(row['lon']) or pd.isna(row['lat']):
        return pd.Series([None, None])
    
    # always_xy=True 설정 시 (경도, 위도) 순서로 입력하면 (X, Y) 순서로 반환됨
    x, y = transformer.transform(row['lon'], row['lat'])
    return pd.Series([x, y])

if __name__ == "__main__":
    FILE_PATH = './data/drainpipe/sensor_metadata_with_coords.csv'
    
    # 1. 데이터 로드
    df = load_csv(file_path=FILE_PATH)
    
    if df is not None:
        # 2. PyProj Transformer 설정 (EPSG:4326 -> EPSG:5179)
        # always_xy=True: 입력과 출력을 항상 (X/경도, Y/위도) 순서로 고정
        transformer = Transformer.from_crs("EPSG:4326", "EPSG:5179", always_xy=True)
        
        print(f"총 {len(df)}건 데이터의 좌표계 변환(4326 -> 5179)을 시작합니다...")
        
        # 3. 변환 적용 (새로운 컬럼 x_5179, y_5179 생성)
        df[['x_5179', 'y_5179']] = df.apply(
            lambda row: convert_4326_to_5179(row, transformer), 
            axis=1
        )
        
        # 4. 결과 확인
        print("\n[ 좌표 변환 결과 미리보기 ]")
        # 주요 컬럼들만 뽑아서 확인 (unq_no가 index로 되어있지 않다면 포함)
        check_cols = ['pstn_info', 'lat', 'lon', 'x_5179', 'y_5179']
        print(df[check_cols].head())
        
        # 5. 결과 저장 (기존 파일 덮어쓰기)
        df.to_csv(FILE_PATH, encoding='utf-8-sig', index=False)
        print(f"\n작업 완료! 변환된 컬럼이 {FILE_PATH}에 추가되었습니다.")