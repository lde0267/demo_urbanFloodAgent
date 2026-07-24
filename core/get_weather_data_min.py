import pandas as pd
import requests
import os
from datetime import datetime, timedelta
from dotenv import load_dotenv

def fetch_weather_data_minute(api_key, target_time="202208082108", station_id=401):
    """
    기상청 API허브에서 1분 단위 AWS 데이터를 가져옵니다.
    (공식 nph-aws2_min 엔드포인트 사용)
    """
    url = "https://apihub.kma.go.kr/api/typ01/cgi-bin/url/nph-aws2_min"
    
    params = {
        "tm2": target_time,
        "stn": station_id,
        "disp": 0,
        "help": 0,
        "authKey": api_key
    }
    
    try:
        response = requests.get(url, params=params)
        if response.status_code != 200:
            print(f"❌ API 호출 실패 (상태 코드: {response.status_code})")
            return None
            
        raw_text = response.text.strip()
        lines = raw_text.split("\n")
        
        data_lines = [line for line in lines if not line.startswith("#")]
        
        if not data_lines or "AUTH_ERROR" in raw_text:
            print("⚠️ [안내] 기상청 API 인증키가 유효하지 않거나 데이터가 없습니다.")
            return None
            
        parsed_data = []
        for line in data_lines:
            fields = line.split()
            
            # 헤더 길이(18개)를 고려하여 최소 17개 이상인지 확인
            if len(fields) >= 17: 
                def parse_val(val):
                    return float(val) if val not in ['-99.0', '-99.7', '-99.9', '-998', '-999'] else 0.0

                # 원본 헤더 인덱스에 맞춘 정확한 매핑
                # 0:TM, 1:STN, 2:WD1, 3:WS1, 4:WDS, 5:WSS, 6:WD10, 7:WS10, 8:TA, 
                # 9:RE, 10:RN-15m, 11:RN-60m, 12:RN-12H, 13:RN-DAY, 14:HM, 15:PA, 16:PS, 17:TD
                parsed_data.append({
                    "TM": fields[0],                   # 관측 시각
                    "STN": int(fields[1]),             # 지점 번호
                    "WD": parse_val(fields[2]),        # 1분 평균 풍향 (WD1)
                    "WS": parse_val(fields[3]),        # 1분 평균 풍속 (WS1)
                    "TA": parse_val(fields[8]),        # 기온 (TA)
                    "RN_15M": parse_val(fields[10]),   # 15분 누적 강수량 (RN-15m)
                    "RN_60M": parse_val(fields[11]),   # 60분 누적 강수량 (RN-60m)
                    "RN_DAY": parse_val(fields[13]),   # 일 누적 강수량 (RN-DAY)
                    "HM": parse_val(fields[14]),       # 습도 (HM)
                })
        
        if not parsed_data:
            print(f"⚠️ 요청하신 시간({target_time})에 데이터가 없습니다.")
            return None

        df = pd.DataFrame(parsed_data)
        return df
        
    except Exception as e:
        print(f"❌ 에러 발생: {e}")
        return None

# ==========================================
# 실행 제어부
# ==========================================
if __name__ == "__main__":
    load_dotenv()
    API_KEY = os.getenv("KMA_API_HUB_KEY")
    
    # 테스트용 타겟 시각 (강남 폭우 사태)
    target_dt = "202208082108"
    stn_id = 401  # 서초 관측소
    
    print(f"🔍 API 요청 타겟 시각: {target_dt}")
    print(f"🔍 기상청 분 단위(min) API를 호출합니다... (지점: {stn_id})\n")
    
    weather_df = fetch_weather_data_minute(api_key=API_KEY, target_time=target_dt, station_id=stn_id)
    
    if weather_df is not None:
        print("💡 [DataFrame 변환 완료] 결과 출력:")
        print("=" * 85)
        print(weather_df)
        print("=" * 85)