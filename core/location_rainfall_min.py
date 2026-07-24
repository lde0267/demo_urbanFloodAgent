import json
import os
import pandas as pd
import geopandas as gpd
import numpy as np
from shapely.geometry import Point
from datetime import datetime, timedelta
from typing import List, Dict, Any, Tuple
from dotenv import load_dotenv

# 새로 작성한 1분 단위 API 함수 임포트
from core.get_weather_data_min import fetch_weather_data_minute


# ==========================================
# 1. 공간 탐색 모듈 (GIS)
# ==========================================
class SpatialLocator:
    """GeoPackage 기반으로 목표 지점 주변의 관측소를 탐색합니다."""
    
    def __init__(self, gpkg_path: str):
        self.gpkg_path = gpkg_path
        self.gdf = self._load_data()

    def _load_data(self) -> gpd.GeoDataFrame:
        if not os.path.exists(self.gpkg_path):
            raise FileNotFoundError(f"GeoPackage 파일을 찾을 수 없습니다: {self.gpkg_path}")
        return gpd.read_file(self.gpkg_path)

    def find_nearest_stations(self, target_x: float, target_y: float, n_stations: int = 3) -> Tuple[List[int], List[float]]:
        target_point = Point(target_x, target_y)
        self.gdf['distance'] = self.gdf.geometry.distance(target_point)
        
        nearest = self.gdf.nsmallest(n_stations, 'distance')
        return nearest['station_idx'].tolist(), nearest['distance'].tolist()


# ==========================================
# 2. 보간 연산 모듈 (Math)
# ==========================================
class IDWInterpolator:
    """역거리 가중치(IDW) 수학 연산을 처리합니다."""
    
    @staticmethod
    def calculate(values: List[float], distances: List[float], power: float = 2.0) -> float:
        if not values or not distances:
            return 0.0
            
        if 0 in distances:
            exact_index = distances.index(0)
            return values[exact_index]
            
        dist_arr = np.array(distances)
        val_arr = np.array(values)
        
        inv_dists = 1.0 / (dist_arr ** power)
        weights = inv_dists / np.sum(inv_dists)
        
        return float(np.dot(val_arr, weights))


# ==========================================
# 3. 날씨 데이터 수집 및 정제 모듈 (수정됨)
# ==========================================
class WeatherAPIClient:
    def __init__(self, api_key: str):
        self.api_key = api_key

    def fetch_history_for_stations(self, time_str: str, station_ids: List[int]) -> Dict[str, Any]:
        # RN_DAY 배열을 추가하여 한 번의 API 호출로 모든 강수 데이터를 가져옵니다.
        valid_data = {'TA': [], 'WS': [], 'RN_15M': [], 'RN_60M': [], 'RN_DAY': [], 'HM': []}
        valid_indices = []

        for idx, st_id in enumerate(station_ids):
            df = fetch_weather_data_minute(self.api_key, time_str, st_id)
            if df is not None and not df.empty:
                row = df.iloc[0]
                valid_data['TA'].append(row["TA"])
                valid_data['WS'].append(row["WS"])
                valid_data['RN_15M'].append(row["RN_15M"]) 
                valid_data['RN_60M'].append(row["RN_60M"])
                valid_data['RN_DAY'].append(row["RN_DAY"]) # 일 누적 강수량 추가
                valid_data['HM'].append(row["HM"] if row["HM"] > 0 else 0)
                valid_indices.append(idx)
                
        return {"data": valid_data, "valid_indices": valid_indices}
    
    # fetch_24h_accumulated 함수는 완전히 삭제했습니다!


# ==========================================
# 4. 에이전트 페이로드 빌더 (수정됨)
# ==========================================
class AgentPayloadBuilder:
    def __init__(self, locator: SpatialLocator, api_client: WeatherAPIClient):
        self.locator = locator
        self.api_client = api_client

    def build_rainfall_timeseries(
        self,
        target_time_str: str,
        target_x: float,
        target_y: float,
        hours: float = 1,
        interval_minutes: int = 15,
    ) -> List[Dict[str, Any]]:
        """
        지정 시각으로부터 과거 `hours`시간 동안, `interval_minutes` 간격으로
        15분 누적 강수량(rain_15m_mm)을 IDW 보간해 시계열로 반환합니다.
        (시간 오름차순, 각 값은 해당 시각 직전 15분간 누적된 강수량)

        :return: [{"time": "YYYY-MM-DD HH:MM", "rain_15m_mm": float}, ...]
        """
        target_dt = datetime.strptime(target_time_str, "%Y%m%d%H%M")
        bars = int(hours * 60 / interval_minutes)

        station_ids, distances = self.locator.find_nearest_stations(target_x, target_y)

        series = []
        for i in range(bars - 1, -1, -1):
            point_dt = target_dt - timedelta(minutes=interval_minutes * i)
            point_time_str = point_dt.strftime("%Y%m%d%H%M")

            weather_res = self.api_client.fetch_history_for_stations(point_time_str, station_ids)
            valid_idx = weather_res["valid_indices"]

            rain_15m = None
            if valid_idx:
                valid_distances = [distances[idx] for idx in valid_idx]
                rain_15m = round(
                    IDWInterpolator.calculate(weather_res["data"]["RN_15M"], valid_distances), 1
                )

            series.append({
                "time": point_dt.strftime("%Y-%m-%d %H:%M"),
                "rain_15m_mm": rain_15m,
            })

        return series

    def build_payload(self, target_time_str: str, target_x: float, target_y: float) -> str:
        target_dt = datetime.strptime(target_time_str, "%Y%m%d%H%M")
        
        station_ids, distances = self.locator.find_nearest_stations(target_x, target_y)
        
        time_series_history = []
        final_day_rain = 0.0 # 금일 누적 강수량을 저장할 변수
        
        # for i in range(3, -1, -1): # 과거 3개 데이터
        for i in [0]:
            hist_dt = target_dt - timedelta(hours=i)
            hist_time_str = hist_dt.strftime("%Y%m%d%H%M")
            
            weather_res = self.api_client.fetch_history_for_stations(hist_time_str, station_ids)
            valid_idx = weather_res["valid_indices"]
            
            if not valid_idx:
                continue
                
            valid_distances = [distances[idx] for idx in valid_idx]
            data = weather_res["data"]
            
            # i == 0 일 때가 '현재 시각(Target Time)'입니다. 이때 RN_DAY를 추출합니다.
            if i == 0:
                final_day_rain = round(IDWInterpolator.calculate(data['RN_DAY'], valid_distances), 1)
            
            time_series_history.append({
                "time": hist_dt.strftime("%Y-%m-%dT%H:%M:00+09:00"),
                "temperature_C": round(IDWInterpolator.calculate(data['TA'], valid_distances), 1),
                "wind_speed_m_s": round(IDWInterpolator.calculate(data['WS'], valid_distances), 1),
                "rain_15m_mm": round(IDWInterpolator.calculate(data['RN_15M'], valid_distances), 1),
                "rain_60m_mm": round(IDWInterpolator.calculate(data['RN_60M'], valid_distances), 1),
                "humidity_percent": round(IDWInterpolator.calculate(data['HM'], valid_distances), 1)
            })

        # 최종 JSON 조립
        payload = {
            "target_location": {
                "epsg_5179_x": target_x,
                "epsg_5179_y": target_y,
                "interpolated_stations": station_ids
            },
            "current_time": target_dt.strftime("%Y-%m-%dT%H:%M:00+09:00"),
            "rain_summary": {
                "today_accumulated_mm": final_day_rain  # past_24h 대신 직관적인 이름으로 변경
            },
            "time_series_history": time_series_history
        }
        
        return json.dumps(payload, ensure_ascii=False, indent=2)


# ==========================================
# 메인 실행부
# ==========================================
if __name__ == "__main__":
    load_dotenv()
    API_KEY = os.getenv("KMA_API_HUB_KEY")
    
    locator = SpatialLocator(gpkg_path="./data/station/aws_stations_5179.gpkg")
    api_client = WeatherAPIClient(api_key=API_KEY)
    payload_builder = AgentPayloadBuilder(locator=locator, api_client=api_client)
    
    # 실행 시각을 분 단위 데이터가 확인되었던 "21시 08분"으로 세팅
    TARGET_TIME = "202208082108" 
    TARGET_X = 958500.0  
    TARGET_Y = 1944500.0 
    
    print("🚀 에이전트 전송용 공간 IDW 정제 파이프라인 가동 (분 단위 적용)\n")
    final_json = payload_builder.build_payload(TARGET_TIME, TARGET_X, TARGET_Y)
    
    print(final_json)
    
    # 파일 저장
    file_name = f"idw_weather_min_payload_{TARGET_TIME}.json"
    with open(file_name, "w", encoding="utf-8") as file:
        file.write(final_json)
    print(f"\n💾 성공적으로 파일이 저장되었습니다: {file_name}")