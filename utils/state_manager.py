import streamlit as st

def init_session_state():
    """앱에서 사용하는 Streamlit 세션 상태를 초기화합니다."""
    if "clicked_point" not in st.session_state:
        st.session_state.clicked_point = None

    if "clicked_unq_no" not in st.session_state:
        st.session_state.clicked_unq_no = None

    if "target_time" not in st.session_state:
        st.session_state.target_time = "202208082130"

    if "report_cache" not in st.session_state:
        st.session_state.report_cache = {}

    if "messages" not in st.session_state:
        st.session_state.messages = [
            {
                "role": "assistant", 
                "content": "안녕하세요! 지도에서 분석할 지점을 클릭하고, 시각과 함께 지시를 내려주세요.\n\n*(예: '202208082100 이 시각 기상 상태 분석해줘')*"
            }
        ]