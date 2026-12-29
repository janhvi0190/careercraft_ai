import io
import streamlit as st
from gtts import gTTS
from auth import authenticate_user, init_db, register_user
from pdf_exporter import export_plan_to_pdf
from roadmap_engine import (
    ask_roadmap_chatbot,
    clean_text_for_speech,
    generate_roadmap_and_courses,
    transcribe_voice_answer,
)

st.set_page_config(
    page_title="CareerCraft AI",
    page_icon="🧭",
    layout="wide",
)
# ---------------- CUSTOM DARK STYLING ----------------
st.markdown(
    """
    <style>
    .stApp {
        background-color: #0B0F19 !important;
        color: #F8FAFC !important;
    }
    [data-testid="stHeader"] {
        background-color: #0B0F19 !important;
    }
    .stMarkdown, .stText, p, label, h1, h2, h3, h4, span {
        color: #F8FAFC !important;
    }
    .hero-banner {
        background: linear-gradient(90deg, #4F46E5 0%, #0EA5E9 100%);
        padding: 1.4rem 1.8rem;
        border-radius: 14px;
        color: white !important;
        margin-bottom: 1.2rem;
        box-shadow: 0 4px 18px rgba(79, 70, 229, 0.35);
    }
    .hero-banner h1 {
        color: white !important;
        margin: 0;
        font-size: 2rem;
    }
    .hero-banner p {
        color: #E0E7FF !important;
        margin: 0.3rem 0 0 0;
        font-size: 1.05rem;
    }
    .section-badge {
        display: inline-block;
        background-color: #1E1B4B;
        color: #A5B4FC !important;
        border: 1px solid #4F46E5;
        padding: 4px 12px;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.85rem;
        margin-bottom: 0.5rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


init_db()


def text_to_mp3(text: str) -> bytes:
    """Converts text into playable MP3 audio for Read Mode."""
    clean_str = clean_text_for_speech(text)
    if not clean_str:
        clean_str = "Here is your career guidance response."
    tts = gTTS(text=clean_str, lang="en", slow=False)
    mp3_fp = io.BytesIO()
    tts.write_to_fp(mp3_fp)
    return mp3_fp.getvalue()


# ---------------- AUTHENTICATION GATE ----------------
if "user_email" not in st.session_state:
    _, col_mid, _ = st.columns([1, 2.2, 1])
    with col_mid:
        st.markdown(
            """
            <div class="hero-banner" style="text-align:center;">
                <h1>🧭 CareerCraft AI</h1>
                <p>Intelligent Career Roadmaps, Skill Trees & AI Voice Mentor</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        tab_login, tab_signup = st.tabs(["🔐 Login", "📝 Create Account"])

        with tab_login:
            with st.form("login_form"):
                login_email = st.text_input("Email Address", placeholder="student@example.com")
                login_pass = st.text_input("Password", type="password")
                login_submit = st.form_submit_button("Login", type="primary", use_container_width=True)

                if login_submit:
                    success, message = authenticate_user(login_email, login_pass)
                    if success:
                        st.session_state["user_email"] = login_email.strip().lower()
                        st.rerun()
                    else:
                        st.error(message)

        with tab_signup:
            with st.form("signup_form"):
                reg_email = st.text_input("Email Address", placeholder="student@example.com")
                reg_pass = st.text_input(
                    "Create Strong Password",
                    type="password",
                    help="Min 8 chars, 1 uppercase, 1 lowercase, 1 number, 1 symbol (!@#$...)",
                )
                reg_confirm = st.text_input("Confirm Password", type="password")
                reg_submit = st.form_submit_button("Create Secure Account", use_container_width=True)

                if reg_submit:
                    if reg_pass != reg_confirm:
                        st.error("Passwords do not match.")
                    else:
                        success, message = register_user(reg_email, reg_pass)
                        if success:
                            st.success(message)
                        else:
                            st.error(message)
    st.stop()


# ---------------- TOP HEADER ----------------
head_c1, head_c2 = st.columns([5, 1])
with head_c1:
    st.markdown(
        f"""
        <div class="hero-banner">
            <h1>🧭 CareerCraft AI</h1>
            <p>Welcome back, <b>{st.session_state['user_email']}</b> — Let's map your future!</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
with head_c2:
    st.write("")
    st.write("")
    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.clear()
        st.rerun()

QUESTIONS = [
    (
        "q1",
        "1. What are you studying right now?",
        "e.g., 2nd year B.Tech Computer Science, B.Com, 12th Science, Diploma in Mechanical...",
    ),
    (
        "q2",
        "2. What are you interested in? (like which subjects)",
        "e.g., Python programming, mathematics, graphic design, finance, electronics...",
    ),
    (
        "q3",
        "3. What is your dream job or in which field you want to build your career?",
        "e.g., AI Engineer, Data Analyst, Product Designer, Investment Banker, EV Engineer...",
    ),
]

if "current_step" not in st.session_state:
    st.session_state["current_step"] = 0

for key, _, _ in QUESTIONS:
    if key not in st.session_state:
        st.session_state[key] = ""


# ---------------- STEP-BY-STEP QUESTIONNAIRE ----------------
if "career_result" not in st.session_state:
    _, center_col, _ = st.columns([1, 2.6, 1])
    with center_col:
        step = st.session_state["current_step"]
        key, question_text, placeholder_text = QUESTIONS[step]

        st.progress((step + 1) / len(QUESTIONS), text=f"Step {step + 1} of {len(QUESTIONS)}")

        with st.container(border=True):
            st.markdown(f'<span class="section-badge">Question {step + 1}</span>', unsafe_allow_html=True)
            st.subheader(question_text)
            st.caption("Type your answer below or click the microphone to speak.")

            col_text, col_voice = st.columns([2.2, 1])

            with col_voice:
                audio_val = st.audio_input("🎤 Voice Input", key=f"audio_{key}")
                if audio_val is not None:
                    audio_bytes = audio_val.getvalue()
                    if st.session_state.get(f"last_audio_{key}") != audio_bytes:
                        with st.spinner("Transcribing voice..."):
                            try:
                                transcribed = transcribe_voice_answer(audio_bytes, audio_val.type)
                                st.session_state[key] = transcribed
                                st.session_state[f"last_audio_{key}"] = audio_bytes
                                st.rerun()
                            except Exception as err:
                                st.error(f"Voice error: {err}")

            with col_text:
                st.session_state[key] = st.text_area(
                    label="Your Answer",
                    value=st.session_state[key],
                    placeholder=placeholder_text,
                    height=105,
                    key=f"input_{key}",
                    label_visibility="collapsed",
                )

        nav_col1, nav_col2 = st.columns([1, 2])

        with nav_col1:
            if step > 0:
                if st.button("⬅️ Previous", use_container_width=True):
                    st.session_state["current_step"] -= 1
                    st.rerun()

        with nav_col2:
            if step < len(QUESTIONS) - 1:
                if st.button("Next Question ➡️", type="primary", use_container_width=True):
                    if not st.session_state[key].strip():
                        st.warning("Please enter or record your answer first.")
                    else:
                        st.session_state["current_step"] += 1
                        st.rerun()
            else:
                if st.button("🚀 Build My Career Blueprint", type="primary", use_container_width=True):
                    if not st.session_state[key].strip():
                        st.warning("Please enter or record your answer first.")
                    else:
                        answers = {k: st.session_state[k].strip() for k, _, _ in QUESTIONS}
                        with st.spinner("Building your jobs table, Beginner-to-Pro skills, flowcharts & Read Mode audio..."):
                            try:
                                result = generate_roadmap_and_courses(answers)
                                st.session_state["career_result"] = result
                                st.session_state["saved_answers"] = answers
                                st.session_state["plan_audio"] = text_to_mp3(result["speech_text"])

                                welcome_text = (
                                    f"Hi! I have generated your career plan for **{answers['q3']}**.\n"
                                    "- Ask me anything by **typing** or using the **microphone** below!\n"
                                    "- Every answer I give includes a **🔊 Read Mode** audio player."
                                )
                                st.session_state["chat_messages"] = [
                                    {
                                        "role": "assistant",
                                        "content": welcome_text,
                                        "audio": text_to_mp3(welcome_text),
                                    }
                                ]
                                st.rerun()
                            except Exception as exc:
                                st.error(f"Error generating plan: {exc}")
# ---------------- COLORFUL DASHBOARD & INTERACTIVE CHATBOT ----------------
else:
    res = st.session_state["career_result"]
    saved_answers = st.session_state["saved_answers"]

    bar1, bar2 = st.columns([4, 1])
    with bar1:
        st.subheader(f"🎯 Your Career Blueprint: {saved_answers['q3']}")
    with bar2:
        if st.button("🔄 New Search", use_container_width=True):
            for k_clear in ["career_result", "saved_answers", "plan_audio", "chat_messages"]:
                st.session_state.pop(k_clear, None)
            st.session_state["current_step"] = 0
            for k, _, _ in QUESTIONS:
                st.session_state[k] = ""
            st.rerun()

    # READ ALOUD MODE FOR ENTIRE CAREER PLAN
    with st.container(border=True):
        r_col1, r_col2 = st.columns([1.3, 2])
        with r_col1:
            st.markdown("### 🔊 Read Mode (Full Career Plan)")
            st.caption("Click play to have CareerCraft AI read your jobs, skills, and roadmap aloud.")
        with r_col2:
            if "plan_audio" in st.session_state:
                st.audio(st.session_state["plan_audio"], format="audio/mp3")

    # TWO VISUAL FLOWCHARTS SIDE-BY-SIDE
    fc1, fc2 = st.columns(2)
    with fc1:
        with st.container(border=True):
            st.markdown("### 🧠 Skill Development Flowchart")
            if res.get("skill_flowchart"):
                try:
                    st.graphviz_chart(res["skill_flowchart"], use_container_width=True)
                except Exception:
                    st.info("See the Skills tab below for Beginner to Pro details.")
    with fc2:
        with st.container(border=True):
            st.markdown("### 🗺️ 6-Month Roadmap Flowchart")
            if res.get("roadmap_flowchart"):
                try:
                    st.graphviz_chart(res["roadmap_flowchart"], use_container_width=True)
                except Exception:
                    st.info("See the Roadmap tab below for step-by-step milestones.")

    # ORGANIZED COLORFUL TABS
    tab1, tab2, tab3, tab4 = st.tabs([
        "💼 Jobs, Salaries & Demand",
        "📈 Beginner → Pro Skills",
        "📌 Pointwise Roadmap",
        "🎓 Direct Course Links",
    ])

    with tab1:
        st.markdown(res["jobs"])

    with tab2:
        st.markdown(res["skills"])

    with tab3:
        st.markdown(res["roadmap"])

    with tab4:
        st.markdown(res["courses"])

    # PDF EXPORT
    pdf_data = export_plan_to_pdf(
        user_email=st.session_state["user_email"],
        dream_job=saved_answers["q3"],
        full_plan=res["full_text"],
    )
    st.download_button(
        label="📄 Download Complete Career Plan (PDF)",
        data=pdf_data,
        file_name="CareerCraft_AI_Blueprint.pdf",
        mime="application/pdf",
        use_container_width=True,
    )

    st.divider()

    # ---------------- INTERACTIVE VOICE + TEXT CHATBOT WITH READ MODE ----------------
    st.subheader("💬 Interactive AI Career Chatbot (Type or Speak)")
    st.caption("Ask follow-up questions about your roadmap—every AI reply includes **🔊 Read Mode** so you can listen to the answer!")

    chat_box = st.container(height=380, border=True)
    with chat_box:
        for msg in st.session_state.get("chat_messages", []):
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if msg["role"] == "assistant" and msg.get("audio"):
                    st.caption("🔊 Read Answer Aloud:")
                    st.audio(msg["audio"], format="audio/mp3")

    # Voice + Text Input Bar for Chatbot
    v_col, t_col = st.columns([1, 2.5])
    with v_col:
        chat_audio = st.audio_input("🎤 Ask by Voice", key="chatbot_voice_input")
    with t_col:
        st.write("")
        typed_question = st.chat_input("Type your question about skills, salaries, projects, or courses...")

    final_user_query = None

    # Handle Voice Question in Chatbot
    if chat_audio is not None:
        c_bytes = chat_audio.getvalue()
        if st.session_state.get("last_chat_audio") != c_bytes:
            with st.spinner("Listening to your question..."):
                try:
                    spoken_q = transcribe_voice_answer(c_bytes, chat_audio.type)
                    st.session_state["last_chat_audio"] = c_bytes
                    if spoken_q:
                        final_user_query = spoken_q
                except Exception as err:
                    st.error(f"Voice recognition error: {err}")

    # Handle Typed Question in Chatbot
    if typed_question:
        final_user_query = typed_question

    # Process Chatbot Response + Generate Read Aloud Audio for the Answer
    if final_user_query:
        st.session_state["chat_messages"].append({"role": "user", "content": final_user_query})
        with st.spinner("Thinking & preparing Read Mode audio..."):
            reply_text = ask_roadmap_chatbot(
                user_question=final_user_query,
                answers=saved_answers,
                career_plan=res["full_text"],
                chat_history=st.session_state["chat_messages"],
            )
            reply_audio = text_to_mp3(reply_text)

        st.session_state["chat_messages"].append(
            {
                "role": "assistant",
                "content": reply_text,
                "audio": reply_audio,
            }
        )
        st.rerun()
