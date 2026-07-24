import os
import google.generativeai as genai
from dotenv import load_dotenv

def analyze_weather_with_llm(weather_json_data: str) -> str:
    """
    기상 데이터 JSON을 받아 Gemini LLM에게 분석을 요청하고 결과를 반환합니다.
    """
    load_dotenv()
    
    # 1. API 키 설정 (Google AI Studio에서 발급받은 키를 .env에 GEMINI_API_KEY로 저장하세요)
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return "❌ 시스템 오류: GEMINI_API_KEY가 설정되지 않았습니다."
    
    genai.configure(api_key=api_key)
    
    # 2. 에이전트의 역할(페르소나)을 지정하는 시스템 프롬프트
    system_instruction = (
        "너는 기상 전문가야. "
        "사용자가 제공한 특정 지점의 기상 관측 및 IDW(역거리 가중치) 보간 JSON 데이터를 기반으로 "
        "현재 기상 상황을 정밀하게 분석해줘. 특히 과거 24시간 누적 강수량과 최근 3시간의 강수/바람 추세를 "
        "중점적으로 보고, 이 지역의 잠재적 위험성(예: 침수 가능성)에 대한 전문가적 소견을 덧붙여줘."
    )
    
    # 3. 모델 설정 (System Instruction 지원을 위해 최신 모델 사용)
    model = genai.GenerativeModel(
        model_name="gemini-2.5-flash",
        system_instruction=system_instruction
    )
    
    # 4. 사용자 프롬프트 구성 및 실행
    prompt = f"다음 기상 데이터를 분석해 주십시오:\n\n{weather_json_data}"
    
    try:
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"❌ LLM 분석 중 오류가 발생했습니다: {str(e)}"


def analyze_drain_report_with_llm(report_markdown: str) -> str:
    """
    특정 하수관로 station의 통합 관측 리포트(강수량 시계열 + 수위 시계열이 담긴 마크다운)를
    받아 Gemini LLM에게 침수 위험 분석을 요청하고 결과를 반환합니다.
    """
    load_dotenv()

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return "❌ 시스템 오류: GEMINI_API_KEY가 설정되지 않았습니다."

    genai.configure(api_key=api_key)

    system_instruction = (
        "너는 도시 침수 및 하수관로 방재 전문가야. "
        "사용자가 제공하는 특정 하수관로 station의 통합 관측 리포트(마크다운)에는 "
        "주변 강수량 시계열(15분 단위 누적량)과 해당 station의 실측 수위 시계열이 함께 담겨 있어. "
        "두 데이터를 같이 놓고 다음을 짚어줘: "
        "1) 강수량 증가와 수위 상승 사이에 시차나 상관관계가 보이는지, "
        "2) 현재/최고 수위가 위험한 수준인지, "
        "3) 추이로 볼 때 앞으로 더 상승할 가능성이 있는지, "
        "4) 종합적인 침수 위험도에 대한 전문가 소견. "
        "한국어로, 근거(구체적 시각과 수치)를 들어가며 간결하고 명확하게 답해줘."
    )

    model = genai.GenerativeModel(
        model_name="gemini-2.5-flash",
        system_instruction=system_instruction,
    )

    prompt = f"다음 통합 관측 리포트를 분석해 주십시오:\n\n{report_markdown}"

    try:
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"❌ LLM 분석 중 오류가 발생했습니다: {str(e)}"