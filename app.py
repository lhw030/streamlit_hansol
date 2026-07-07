import json
import urllib.parse

import streamlit as st
from openai import OpenAI

st.set_page_config(page_title="🎵 AI 노래 추천", page_icon="🎵", layout="centered")

st.markdown(
    """
    <style>
    .stApp {
        background: #ffffff;
    }
    .main-title {
        text-align: center;
        font-size: 2.4rem;
        font-weight: 800;
        color: #1a1a1a;
        margin-bottom: 2px;
    }
    .sub-title {
        text-align: center;
        font-size: 1.05rem;
        color: #888;
        margin-bottom: 2rem;
    }
    .song-card {
        background: #f8f9fa;
        border: 1px solid #e9ecef;
        border-radius: 14px;
        padding: 20px 22px;
        margin-bottom: 12px;
        transition: box-shadow 0.2s;
    }
    .song-card:hover {
        box-shadow: 0 4px 16px rgba(0,0,0,0.07);
    }
    .song-title {
        font-size: 1.15rem;
        font-weight: 700;
        color: #1a1a1a;
        margin-bottom: 4px;
    }
    .song-meta {
        color: #777;
        font-size: 0.88rem;
        margin-bottom: 8px;
    }
    .song-reason {
        color: #444;
        font-size: 0.93rem;
        line-height: 1.55;
    }
    .yt-btn {
        display: inline-block;
        background: #ff0000;
        color: white !important;
        padding: 5px 14px;
        border-radius: 8px;
        text-decoration: none;
        font-weight: 600;
        font-size: 0.85rem;
        margin-top: 10px;
    }
    .yt-btn:hover {
        background: #cc0000;
        color: white !important;
    }
    .summary-box {
        background: #f0f4ff;
        border: 1px solid #d0d9f0;
        border-radius: 12px;
        padding: 18px;
        margin-top: 20px;
        color: #333;
        line-height: 1.6;
    }
    .count-selector {
        display: flex;
        gap: 10px;
        justify-content: center;
        margin: 10px 0 6px 0;
    }
    .count-option {
        width: 72px;
        height: 72px;
        border-radius: 14px;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        cursor: pointer;
        border: 2px solid #e0e0e0;
        background: #fafafa;
        transition: all 0.15s;
    }
    .count-option:hover {
        border-color: #aaa;
    }
    .count-option.selected {
        border-color: #ff4b6e;
        background: #fff0f3;
    }
    .count-num {
        font-size: 1.5rem;
        font-weight: 800;
        color: #1a1a1a;
        line-height: 1;
    }
    .count-label {
        font-size: 0.7rem;
        color: #999;
        margin-top: 2px;
    }
    .section-label {
        font-size: 1rem;
        font-weight: 600;
        color: #333;
        margin-bottom: 8px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="main-title">🎵 AI 노래 추천 서비스</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-title">몇 가지 질문에 답하면, AI가 딱 맞는 노래를 추천해 드립니다!</div>',
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("🔑 OpenAI API 설정")
    api_key = st.text_input("OpenAI API Key", type="password", placeholder="sk-...")
    if api_key:
        st.success("API Key가 입력되었습니다!")
    else:
        st.warning("노래 추천을 받으려면 API Key를 입력하세요.")

if "recommendations" not in st.session_state:
    st.session_state.recommendations = None
if "artist_songs" not in st.session_state:
    st.session_state.artist_songs = {}
if "recommend_count" not in st.session_state:
    st.session_state.recommend_count = 5


def youtube_search_url(query: str) -> str:
    return "https://www.youtube.com/results?" + urllib.parse.urlencode({"search_query": query})


def get_recommendations(client, survey_prompt, count):
    system_msg = (
        "당신은 전 세계의 음악에 정통한 음악 큐레이터입니다. "
        "사용자의 취향과 상황에 맞는 최적의 노래를 추천합니다. "
        "실제로 존재하는 곡만 추천하세요. "
        "반드시 아래 JSON 형식으로만 응답하세요. 다른 텍스트는 포함하지 마세요."
    )
    user_msg = f"""{survey_prompt}

반드시 아래 JSON 형식으로 응답하세요. JSON 외 다른 텍스트는 절대 포함하지 마세요:
{{
  "songs": [
    {{
      "title": "곡 제목",
      "artist": "아티스트명",
      "genre": "장르",
      "year": "발매 연도",
      "reason": "추천 이유 2~3문장"
    }}
  ],
  "summary": "전체 추천 요약 한 문단"
}}

총 {count}곡을 추천해 주세요."""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_msg},
            {"role": "user", "content": user_msg},
        ],
        temperature=0.8,
        max_tokens=2000,
    )
    text = response.choices[0].message.content.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1]
        text = text.rsplit("```", 1)[0]
    return json.loads(text)


def get_artist_recommendations(client, artist):
    system_msg = (
        "당신은 음악 전문 큐레이터입니다. "
        "실제로 존재하는 곡만 추천하세요. "
        "반드시 아래 JSON 형식으로만 응답하세요."
    )
    user_msg = f"""'{artist}'의 대표곡 및 숨겨진 명곡 5곡을 추천해 주세요.
다양한 시기와 분위기의 곡을 골고루 포함해 주세요.

반드시 아래 JSON 형식으로 응답하세요. JSON 외 다른 텍스트는 절대 포함하지 마세요:
{{
  "artist": "{artist}",
  "description": "아티스트에 대한 간단한 소개 2~3문장",
  "songs": [
    {{
      "title": "곡 제목",
      "genre": "장르",
      "year": "발매 연도",
      "description": "곡 설명 1~2문장"
    }}
  ]
}}"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_msg},
            {"role": "user", "content": user_msg},
        ],
        temperature=0.8,
        max_tokens=1500,
    )
    text = response.choices[0].message.content.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1]
        text = text.rsplit("```", 1)[0]
    return json.loads(text)


def render_recommendations(data):
    st.markdown("## 🎧 AI 추천 결과")

    for i, song in enumerate(data["songs"], 1):
        title = song["title"]
        artist = song["artist"]
        yt_url = youtube_search_url(f"{artist} {title} MV")

        st.markdown(
            f"""<div class="song-card">
  <div class="song-title">🎵 {i}. {title}</div>
  <div class="song-meta">🎤 {artist} · 🎸 {song['genre']} · 📅 {song['year']}</div>
  <div class="song-reason">{song['reason']}</div>
  <a class="yt-btn" href="{yt_url}" target="_blank">▶ YouTube에서 듣기</a>
</div>""",
            unsafe_allow_html=True,
        )

        if st.button(f"🎤 {artist}의 다른 노래 더보기", key=f"artist_{i}_{artist}"):
            if api_key:
                try:
                    client = OpenAI(api_key=api_key)
                    with st.spinner(f"🔍 {artist}의 다른 곡을 찾고 있습니다..."):
                        result = get_artist_recommendations(client, artist)
                    st.session_state.artist_songs[artist] = result
                except Exception as e:
                    st.error(f"오류: {e}")

    if data.get("summary"):
        st.markdown(
            f'<div class="summary-box">📝 <b>추천 요약</b><br>{data["summary"]}</div>',
            unsafe_allow_html=True,
        )


def render_artist_detail(artist, data):
    st.markdown(f"### 🎤 {artist} 추천곡")
    if data.get("description"):
        st.info(data["description"])

    for j, song in enumerate(data["songs"], 1):
        yt_url = youtube_search_url(f"{artist} {song['title']} MV")
        st.markdown(
            f"""<div class="song-card">
  <div class="song-title">🎵 {j}. {song['title']}</div>
  <div class="song-meta">🎸 {song['genre']} · 📅 {song['year']}</div>
  <div class="song-reason">{song['description']}</div>
  <a class="yt-btn" href="{yt_url}" target="_blank">▶ YouTube에서 듣기</a>
</div>""",
            unsafe_allow_html=True,
        )


# --- 설문 조사 ---
st.divider()
st.subheader("📋 설문 조사")

mood = st.select_slider(
    "1️⃣ 지금 기분이 어떤가요?",
    options=["매우 우울", "조금 우울", "그저 그래요", "기분 좋아요", "최고로 신나요!"],
    value="그저 그래요",
)

genre = st.multiselect(
    "2️⃣ 좋아하는 음악 장르를 선택하세요 (복수 선택 가능)",
    ["K-POP", "팝(Pop)", "R&B/소울", "힙합/랩", "록/메탈", "발라드", "재즈", "클래식", "EDM/일렉트로닉", "인디/포크"],
    default=["K-POP"],
)

situation = st.radio(
    "3️⃣ 어떤 상황에서 음악을 들을 건가요?",
    ["출퇴근/이동 중", "운동할 때", "공부/집중할 때", "잠들기 전", "친구들과 놀 때", "혼자 힐링할 때", "드라이브"],
)

era = st.selectbox(
    "4️⃣ 선호하는 시대를 골라주세요",
    ["최신곡 (2023~현재)", "2010년대", "2000년대", "1990년대", "1980년대 이전", "상관없음"],
)

language = st.multiselect(
    "5️⃣ 선호하는 노래 언어",
    ["한국어", "영어", "일본어", "스페인어", "상관없음"],
    default=["한국어"],
)

energy = st.slider("6️⃣ 원하는 에너지 레벨 (1: 차분 ~ 10: 격렬)", 1, 10, 5)

extra = st.text_area(
    "7️⃣ 추가로 원하는 분위기나 요청 사항이 있나요? (선택)",
    placeholder="예: 비 오는 날 듣기 좋은 노래, 이별 후 위로가 되는 노래 등",
)

st.divider()

# --- 곡 수 선택 (카드형) ---
st.markdown('<div class="section-label">추천받을 곡 수를 선택하세요</div>', unsafe_allow_html=True)

count_options = [
    {"num": 3, "label": "간단히"},
    {"num": 5, "label": "적당히"},
    {"num": 7, "label": "넉넉히"},
    {"num": 10, "label": "듬뿍!"},
]

cols = st.columns(4)
for idx, opt in enumerate(count_options):
    with cols[idx]:
        selected = st.session_state.recommend_count == opt["num"]
        if selected:
            btn_type = "primary"
        else:
            btn_type = "secondary"
        if st.button(
            f"{opt['num']}곡\n{opt['label']}",
            key=f"count_{opt['num']}",
            type=btn_type,
            use_container_width=True,
        ):
            st.session_state.recommend_count = opt["num"]
            st.rerun()

st.caption(f"현재 선택: **{st.session_state.recommend_count}곡**")

st.divider()

if st.button("🎶 노래 추천 받기", type="primary", use_container_width=True):
    if not api_key:
        st.error("사이드바에서 OpenAI API Key를 먼저 입력해 주세요!")
    elif not genre:
        st.error("장르를 최소 1개 이상 선택해 주세요!")
    else:
        survey_prompt = f"""## 설문 결과
- 현재 기분: {mood}
- 좋아하는 장르: {', '.join(genre)}
- 음악 듣는 상황: {situation}
- 선호 시대: {era}
- 선호 언어: {', '.join(language)}
- 원하는 에너지 레벨: {energy}/10
- 추가 요청: {extra if extra else '없음'}"""

        try:
            client = OpenAI(api_key=api_key)
            with st.spinner("🎧 AI가 당신에게 맞는 노래를 찾고 있습니다..."):
                data = get_recommendations(client, survey_prompt, st.session_state.recommend_count)
            st.session_state.recommendations = data
            st.session_state.artist_songs = {}
            st.balloons()
        except json.JSONDecodeError:
            st.error("AI 응답을 처리하는 데 실패했습니다. 다시 시도해 주세요.")
        except Exception as e:
            st.error(f"오류가 발생했습니다: {e}")

# --- 결과 렌더링 ---
if st.session_state.recommendations:
    st.divider()
    render_recommendations(st.session_state.recommendations)

    if st.session_state.artist_songs:
        st.divider()
        for artist, data in st.session_state.artist_songs.items():
            render_artist_detail(artist, data)
