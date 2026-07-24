import os
import pandas as pd

def load_csv(file_path='./data/drainpipe/tv_swm_wal_mea_202508.csv'):
    """
    지정된 경로의 CSV 파일을 읽어 pandas DataFrame으로 반환합니다.
    """
    if not os.path.exists(file_path):
        print(f"에러: 해당 경로에서 파일을 찾을 수 없습니다 ({file_path})")
        return None
        
    try:
        # utf-8-sig 인코딩을 사용하여 한글 깨짐 방지
        df = pd.read_csv(file_path, encoding='cp949')
        return df
    except Exception as e:
        print(f"파일을 읽는 중 오류가 발생했습니다: {e}")
        return None

if __name__ == "__main__":
    # ==========================================
    # 1. 설정 및 API 키 입력
    # ==========================================
    FILE_PATH = './data/drainpipe/drain_fill_data_202208.csv'
    

    # ==========================================
    # 2. 데이터 로드 및 전처리
    # ==========================================
    df = load_csv(file_path=FILE_PATH)
    print(df.head())