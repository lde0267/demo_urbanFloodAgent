import os
import re
import requests
import pandas as pd
from tqdm import tqdm  # 진행률 표시 라이브러리
from dotenv import load_dotenv

# pandas의 apply에 tqdm 진행률 바를 적용하기 위한 설정
tqdm.pandas()

def load_csv(file_path='./data/drainpipe/tv_swm_wal_mea_202508.csv'):
    """
    지정된 경로의 CSV 파일을 읽어 pandas DataFrame으로 반환합니다.
    """
    if not os.path.exists(file_path):
        print(f"에러: 해당 경로에서 파일을 찾을 수 없습니다 ({file_path})")
        return None
        
    try:
        # utf-8-sig 인코딩을 사용하여 한글 깨짐 방지
        df = pd.read_csv(file_path, encoding='utf-8-sig')
        return df
    except Exception as e:
        print(f"파일을 읽는 중 오류가 발생했습니다: {e}")
        return None

def get_lat_lon_kakao(address, api_key):
    """
    카카오 API를 이용해 주소를 위도/경도로 변환하는 함수.

    다음과 같은 지저분한 표기를 정리해가며 재시도합니다.
    - "시설명(구 동 번지)" 처럼 실제 주소가 괄호 안에 있는 경우: 괄호 안 내용을 후보로 우선 시도
    - "631앞~633앞" 같은 범위/꺾쇠(<>) 표기: 첫 구간만 사용
    - "631앞" 처럼 번지수에 붙은 "앞/뒤/옆/내/안/위" 등의 조사 제거
    - 그래도 안 되면 뒤 단어부터 하나씩 지워가며 재검색 (예: "OO구 OO동 12 앞 맨홀" -> "OO구 OO동 12")
    """
    if pd.isna(address) or not str(address).strip():
        return None, None

    raw = str(address).strip()

    url = "https://dapi.kakao.com/v2/local/search/address.json"
    headers = {"Authorization": f"KakaoAK {api_key}"}

    def normalize(text):
        text = text.split('~')[0]  # 범위 표기는 첫 구간만 사용
        text = re.sub(r'(\d)(앞|뒤|옆|내|안|위)', r'\1', text)  # 번지수에 붙은 조사 제거
        return text.strip()

    def search(query):
        if not query:
            return None
        try:
            response = requests.get(url, headers=headers, params={"query": query})
            if response.status_code != 200:
                print(f"Kakao API 에러 ({response.status_code}, {query}): {response.text}")
                return None
            documents = response.json().get('documents')
            if documents:
                match = documents[0]
                return float(match['y']), float(match['x'])
        except Exception as e:
            print(f"Error fetching address {query}: {e}")
        return None

    # 괄호 안 내용은 중첩되지 않은 것만 추출 (예: "...<메모(진짜주소)메모>..." -> "진짜주소")
    bracket_contents = re.findall(r'\(([^()]*)\)', raw)
    # 꺾쇠 블록 전체 제거 후, 남은 단순 괄호도 제거해 시설명/도로명 등 바깥쪽 텍스트를 얻음
    outside = re.sub(r'<[^<>]*>', '', raw)
    outside = re.sub(r'\([^()]*\)', '', outside).strip()

    candidates = [b for b in bracket_contents if re.search(r'(시|구|동|읍|면|리|로|길)', b)]
    candidates.append(outside)

    for candidate in candidates:
        words = normalize(candidate).split()
        while len(words) >= 1:
            result = search(" ".join(words))
            if result:
                return result
            words.pop()

    return None, None


if __name__ == "__main__":
    # ==========================================
    # 1. 설정 및 API 키 입력
    # ==========================================
    load_dotenv()
    KAKAO_REST_API_KEY = os.getenv("KAKAO_REST_API_KEY")
    FILE_PATH = './data/drainpipe/tv_swm_wal_mea_202508.csv'
    SAVE_PATH = './data/drainpipe/sensor_metadata_with_coords.csv'

    # ==========================================
    # 2. 데이터 로드 및 전처리
    # ==========================================
    df = load_csv(file_path=FILE_PATH)

    if df is not None:
        # 메타데이터 컬럼 추출 및 중복 제거
        metadata_cols = ['unq_no', 'se_cd', 'se_nm', 'pstn_info']
        sensor_metadata = df[metadata_cols].drop_duplicates().copy()

        sensor_metadata = sensor_metadata.copy()
        # unq_no를 DataFrame의 Index(Primary Key 역할)로 설정
        sensor_metadata.set_index('unq_no', inplace=True)

        print(f"총 {len(sensor_metadata)}개의 고유 센서 데이터를 추출했습니다.")
        print("-" * 50)

        # ==========================================
        # 3. 카카오 API로 좌표 추출
        # ==========================================
        print("카카오 API를 활용하여 좌표 변환을 시작합니다...")
        
        # progress_apply를 사용하여 변환 진행률 표시
        sensor_metadata[['lat', 'lon']] = sensor_metadata.progress_apply(
            lambda row: pd.Series(get_lat_lon_kakao(row['pstn_info'], KAKAO_REST_API_KEY)), 
            axis=1
        )
        
        # ==========================================
        # 4. 결과 확인 및 저장
        # ==========================================
        print("\n[ 좌표 변환 결과 미리보기 ]")
        print(sensor_metadata[['pstn_info', 'lat', 'lon']].head())
        print("-" * 50)
        
        # 변환 실패한 데이터 확인
        failed_rows = sensor_metadata[sensor_metadata['lat'].isnull()]
        if not failed_rows.empty:
            print(f"변환 실패 데이터: 총 {len(failed_rows)}건")
            print("API가 인식하지 못한 주소들입니다. (수동 확인 필요)")
            print(failed_rows['pstn_info'].head())
        else:
            print("모든 주소의 좌표 변환에 성공했습니다!")

        # API로 추출한 데이터를 새 CSV 파일로 저장 (한글 깨짐 방지 utf-8-sig)
        sensor_metadata.to_csv(SAVE_PATH, encoding='utf-8-sig')
        print(f"\n작업 완료! 변환된 데이터가 저장되었습니다: {SAVE_PATH}")