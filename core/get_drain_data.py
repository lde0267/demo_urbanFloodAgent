import os
import requests
from datetime import datetime, timedelta
from dotenv import load_dotenv
import json

class SeoulDrainpipeAPI:
    """서울시 하수관로 수위 정보 (OA-2527) API 클라이언트"""
    
    BASE_URL = "http://openapi.seoul.go.kr:8088"
    SERVICE_NAME = "DrainpipeMonitoringInfo"
    
    def __init__(self):
        # .env 파일에서 API 키 로드
        load_dotenv()
        self.api_key = os.getenv("SEOUL_OPEN_API_KEY")
        
        if not self.api_key:
            raise ValueError("환경 변수에 'SEOUL_OPEN_API_KEY'가 설정되지 않았습니다.")

    def fetch_water_level(self, gu_code: str, target_time: str, end_time: str = None, start_idx: int = 1, end_idx: int = 1000) -> list:
        """
        특정 자치구와 시각의 하수관로 수위 데이터를 가져옵니다.
        
        :param gu_code: 자치구 코드 (예: '01' 종로구)
        :param target_time: 검색 시작 시각 (YYYYMMDDHH 포맷)
        :param end_time: 검색 종료 시각 (입력하지 않으면 target_time과 동일하게 설정)
        :param start_idx: 요청 시작 위치
        :param end_idx: 요청 종료 위치
        """
        # end_time이 없으면 특정 1시간(target_time) 데이터만 조회하도록 동일하게 설정
        if end_time is None:
            end_time = target_time
            
        # URL 끝에 {target_time}/{end_time} 두 가지가 모두 들어가야 합니다.
        url = f"{self.BASE_URL}/{self.api_key}/json/{self.SERVICE_NAME}/{start_idx}/{end_idx}/{gu_code}/{target_time}/{end_time}"
        
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            if self.SERVICE_NAME in data:
                result_code = data[self.SERVICE_NAME]["RESULT"]["CODE"]
                if result_code == "INFO-000":
                    return data[self.SERVICE_NAME]["row"]
                else:
                    message = data[self.SERVICE_NAME]["RESULT"]["MESSAGE"]
                    print(f"⚠️ API 응답 코드 [{result_code}]: {message}")
                    return []
            elif "RESULT" in data and data["RESULT"]["CODE"] == "INFO-200":
                print(f"ℹ️ 해당 조건({gu_code}, {target_time}~{end_time})에 일치하는 데이터가 없습니다.")
                return []
            else:
                print("❌ 예상치 못한 API 응답 형식입니다:", data)
                return []
                
        except requests.exceptions.RequestException as e:
            print(f"❌ API 요청 중 네트워크 오류가 발생했습니다: {e}")
            return []

    def fetch_by_station(self, unq_no: str, target_time: str) -> list:
        """
        특정 하수관로 고유번호(unq_no)의 데이터를, 지정 시각과 그 이전 1시간 동안 가져옵니다.

        내부적으로 unq_no의 앞 두 자리(예: '05-0014' -> '05')를 자치구 코드로 사용해
        fetch_water_level을 호출한 뒤, 해당 unq_no의 데이터만 걸러서 반환합니다.

        :param unq_no: 하수관로 고유번호 (예: '05-0014')
        :param target_time: 조회 시각. 'YYYYMMDDHH' (정시로 간주) 또는 'YYYYMMDDHHMM' 형식을
                             지원합니다. 정확히 이 시각부터 1시간 전까지만 반환합니다
                             (예: 202208082130 -> 20:30~21:30).
        """
        gu_code = unq_no.split('-')[0]

        # 분 단위가 없으면 정시(00분)로 간주해 정확한 목표 시각을 계산
        minute_part = target_time[10:12] if len(target_time) > 10 else "00"
        target_dt = datetime.strptime(f"{target_time[:10]}{minute_part}", "%Y%m%d%H%M")
        start_dt = target_dt - timedelta(hours=1)

        # API는 시(hour) 단위로만 조회 가능하므로, 목표 범위를 포함하는 시간대를 계산
        query_start_hour = start_dt.strftime("%Y%m%d%H")
        query_end_hour = target_dt.strftime("%Y%m%d%H")

        # 자치구에 station이 많으면 데이터가 1000건(API 기본 응답 제한)을 넘어서
        # 앞부분(이전 시간대)이 잘릴 수 있으므로, 페이지를 나눠 끝까지 모두 가져온다.
        page_size = 1000
        all_rows = []
        start_idx = 1
        while True:
            page = self.fetch_water_level(
                gu_code=gu_code,
                target_time=query_start_hour,
                end_time=query_end_hour,
                start_idx=start_idx,
                end_idx=start_idx + page_size - 1,
            )
            all_rows.extend(page)
            if len(page) < page_size:
                break
            start_idx += page_size

        rows = [row for row in all_rows if row.get("UNQ_NO") == unq_no]

        # 정확히 [목표시각 - 1시간, 목표시각] 범위만 남기고 그 밖은 모두 제외
        start_minute = start_dt.strftime("%Y-%m-%d %H:%M")
        target_minute = target_dt.strftime("%Y-%m-%d %H:%M")
        rows = [
            row for row in rows
            if start_minute <= row.get("MSRMT_YMD", "")[:16] <= target_minute
        ]

        # 오래된 데이터부터 최신 데이터 순으로 정렬 (추이 확인 용이)
        rows.sort(key=lambda row: row.get("MSRMT_YMD", ""))

        return rows

# --- 단독 실행 테스트용 ---
if __name__ == "__main__":
    api = SeoulDrainpipeAPI()
    
    # # 예시: 종로구('01'), 2022년 8월 8일 21시 데이터 조회
    # print("데이터 수집을 시작합니다...")
    # sample_data = api.fetch_water_level(gu_code="23", target_time="2022080821")

    # if sample_data:
    #     print(f"✅ 총 {len(sample_data)}개의 데이터를 성공적으로 가져왔습니다.")
        
    #     # 1. 터미널 출력용
    #     print("데이터 샘플 확인:")
    #     print(json.dumps(sample_data[:2], indent=4, ensure_ascii=False)) # 2개만 미리보기
        
    #     # # 2. JSON 파일로 저장
    #     # file_path = "sample_data.json"
    #     # with open(file_path, "w", encoding="utf-8") as f:
    #     #     json.dump(sample_data, f, indent=4, ensure_ascii=False)
            
    #     # print(f"📁 데이터가 '{file_path}' 파일로 저장되었습니다.")
    # else:
    #     print("데이터를 가져오지 못했습니다.")

    # 예시: 하수관로 번호 '05-0014'의 2022년 8월 8일 21시 데이터 조회
    drainpipe_no = "23-0005"
    target_time = "202208082130"

    print("\n특정 하수관로 데이터를 조회합니다...")
    station_data = api.fetch_by_station(unq_no=drainpipe_no, target_time=target_time)

    if station_data:
        print(f"✅ {drainpipe_no}의 데이터 {len(station_data)}건을 가져왔습니다.")
        for row in station_data:
            print(row)
    else:
        print("데이터를 가져오지 못했습니다.")