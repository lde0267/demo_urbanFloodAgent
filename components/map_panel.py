import streamlit as st
import folium
from streamlit_folium import st_folium

def _match_drain_unq_no(drain_gdf_4326, lat, lng, tol=1e-6):
    """클릭된 좌표가 배수시설 마커와 정확히 일치하면 해당 unq_no를 반환합니다."""
    if lat is None or lng is None:
        return None
    matches = drain_gdf_4326[
        (drain_gdf_4326.geometry.y.sub(lat).abs() < tol)
        & (drain_gdf_4326.geometry.x.sub(lng).abs() < tol)
    ]
    if not matches.empty:
        return matches.iloc[0]["unq_no"]
    return None

def render_map(station_gdf_4326, drain_gdf_4326):
    st.subheader("🗺️ 통합 관측 맵 (Center)")
    
    # ---------------------------------------------------------
    # 1. 세션 상태 초기화 (클릭, 줌, 중심점)
    # ---------------------------------------------------------
    if "prev_last_clicked" not in st.session_state:
        st.session_state.prev_last_clicked = None
    if "prev_last_object_clicked" not in st.session_state:
        st.session_state.prev_last_object_clicked = None
        
    # --- 추가: 지도의 줌 레벨과 중심 좌표 초기화 ---
    if "map_zoom" not in st.session_state:
        st.session_state.map_zoom = 11
    if "map_center" not in st.session_state:
        center_lat = station_gdf_4326.geometry.y.mean()
        center_lon = station_gdf_4326.geometry.x.mean()
        st.session_state.map_center = [center_lat, center_lon]
    
    # ---------------------------------------------------------
    # 2. 지도 생성 (세션에 저장된 위치와 줌 레벨 사용)
    # ---------------------------------------------------------
    m = folium.Map(location=st.session_state.map_center, zoom_start=st.session_state.map_zoom)
    
    # 기상 관측소 (Station) 레이어
    fg_station = folium.FeatureGroup(name="🌦️ 기상 관측소", show=True)
    for idx, row in station_gdf_4326.iterrows():
        folium.Marker(
            location=[row.geometry.y, row.geometry.x],
            popup=folium.Popup(f"<b>관측소 번호: {row.get('station_idx', idx)}</b>", max_width=200),
            tooltip=f"관측소: {row.get('station_idx', idx)}",
            icon=folium.Icon(color="blue", icon="info-sign")
        ).add_to(fg_station)
    fg_station.add_to(m)
        
    # 배수 시설 (Drain) 레이어
    fg_drain = folium.FeatureGroup(name="🚰 배수 시설", show=True)
    for idx, row in drain_gdf_4326.iterrows():
        drain_id = row.get('unq_no', f"배수시설_{idx}")
        folium.Marker(
            location=[row.geometry.y, row.geometry.x],
            popup=folium.Popup(f"<b>하수관로 고유번호: {drain_id}</b>", max_width=200),
            tooltip=f"배수시설: {drain_id} (클릭하여 리포트 생성)",
            icon=folium.Icon(color="green", icon="tint")
        ).add_to(fg_drain)
    fg_drain.add_to(m)

    # 레이어 컨트롤 추가
    folium.LayerControl(position='topright').add_to(m)
    
    # 사용자 클릭 타겟 마커 표시
    if st.session_state.clicked_point:
        target_lat = st.session_state.clicked_point["lat"]
        target_lon = st.session_state.clicked_point["lng"]
        folium.Marker(
            location=[target_lat, target_lon],
            popup="<b>분석 대상 지점</b>",
            tooltip="선택된 타겟",
            icon=folium.Icon(color="red", icon="star")
        ).add_to(m)
    
    # ---------------------------------------------------------
    # 3. 렌더링 및 맵 상태 감지
    # ---------------------------------------------------------
    # key를 고정해 컴포넌트 재마운트를 줄이고, returned_objects를 클릭 관련 값으로만
    # 한정해 지도를 패닝/줌만 해도 매번 rerun이 발생하던 것(깜빡임의 주 원인)을 없앤다.
    map_data = st_folium(
        m,
        use_container_width=True,
        height=650,
        key="main_map",
        returned_objects=["last_clicked", "last_object_clicked"],
    )

    if map_data:
        # ---------------------------------------------------------
        # 4. 클릭 이벤트 처리
        # ---------------------------------------------------------
        current_last_clicked = map_data.get("last_clicked")
        current_last_object_clicked = map_data.get("last_object_clicked")

        new_target_point = None

        if current_last_object_clicked != st.session_state.prev_last_object_clicked:
            new_target_point = current_last_object_clicked
            st.session_state.prev_last_object_clicked = current_last_object_clicked
            st.session_state.prev_last_clicked = current_last_clicked

        elif current_last_clicked != st.session_state.prev_last_clicked:
            new_target_point = current_last_clicked
            st.session_state.prev_last_clicked = current_last_clicked
            st.session_state.prev_last_object_clicked = current_last_object_clicked

        # st.rerun()은 호출하지 않는다: st_folium 값이 바뀐 시점에 이미 Streamlit이
        # 자동으로 rerun을 한 번 수행한 상태라, 여기서 또 호출하면 매 클릭마다
        # 지도가 두 번 다시 그려지며 깜빡였다. 세션 상태만 갱신해두면 이후 위젯들
        # (info_panel 등)은 같은 실행 흐름 안에서 바로 최신 값을 사용하고,
        # 지도 위 빨간 타겟 마커는 다음 상호작용 시 반영된다.
        if new_target_point and (st.session_state.clicked_point != new_target_point):
            st.session_state.clicked_point = new_target_point
            st.session_state.clicked_unq_no = _match_drain_unq_no(
                drain_gdf_4326, new_target_point.get("lat"), new_target_point.get("lng")
            )