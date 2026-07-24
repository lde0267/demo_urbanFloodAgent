import streamlit as st

def render_info(transformer):
    st.subheader("📍 위치 정보")

    if st.session_state.clicked_point:
        lat = st.session_state.clicked_point["lat"]
        lon = st.session_state.clicked_point["lng"]

        x_5179, y_5179 = transformer.transform(lon, lat)

        st.success("타겟 선택 완료")
        st.metric("위도 (WGS84)", f"{lat:.4f}°")
        st.metric("경도 (WGS84)", f"{lon:.4f}°")
        st.markdown("---")
        st.metric("X (EPSG:5179)", f"{x_5179:.1f}")
        st.metric("Y (EPSG:5179)", f"{y_5179:.1f}")
    else:
        st.info("지도에서 임의의 지점을 클릭해보세요.")