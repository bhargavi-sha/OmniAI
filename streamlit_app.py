
import requests
import streamlit as st
from requests.exceptions import RequestException

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="OmniAI | Local AI Workspace",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)

API_URL = "http://127.0.0.1:5000"

# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = True

if "page" not in st.session_state:
    st.session_state.page = "Dashboard"

if "messages" not in st.session_state:
    st.session_state.messages = []

if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = None


# --------------------------------------------------
# THEME
# --------------------------------------------------

if st.session_state.dark_mode:
    BG = "#0B1220"
    SIDEBAR = "#101B2D"
    CARD = "#142238"
    INPUT = "#101D30"
    TEXT = "#E8F0F7"
    MUTED = "#91A3B8"
    BORDER = "#263A52"
else:
    BG = "#F3F7FA"
    SIDEBAR = "#FFFFFF"
    CARD = "#FFFFFF"
    INPUT = "#FFFFFF"
    TEXT = "#172B3A"
    MUTED = "#64748B"
    BORDER = "#DCE6ED"

TEAL = "#14B8A6"
TEAL_DARK = "#0F766E"


# --------------------------------------------------
# CUSTOM CSS
# --------------------------------------------------

st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {{
        font-family: 'Inter', sans-serif;
    }}

    .stApp {{
        background: {BG};
        color: {TEXT};
    }}

    [data-testid="stHeader"] {{
        background: transparent;
    }}

    [data-testid="stSidebar"] {{
        background: {SIDEBAR};
        border-right: 1px solid {BORDER};
    }}

    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {{
        color: {TEXT};
    }}

    .brand {{
        font-size: 25px;
        font-weight: 800;
        letter-spacing: -1px;
        color: {TEXT};
        margin-bottom: 2px;
    }}

    .brand span {{
        color: {TEAL};
    }}

    .brand-caption {{
        color: {MUTED};
        font-size: 11px;
        letter-spacing: 2px;
        text-transform: uppercase;
        margin-bottom: 25px;
    }}

    .eyebrow {{
        color: {TEAL};
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 2px;
        text-transform: uppercase;
        margin-bottom: 9px;
    }}

    .page-title {{
        color: {TEXT};
        font-size: 34px;
        font-weight: 800;
        letter-spacing: -1.2px;
        margin: 0 0 8px 0;
    }}

    .page-subtitle {{
        color: {MUTED};
        font-size: 14px;
        margin-bottom: 28px;
    }}

    .hero {{
        background: linear-gradient(120deg, #102D40, #123E48);
        border: 1px solid #24565D;
        border-radius: 20px;
        padding: 32px;
        margin: 12px 0 28px 0;
    }}

    .hero-label {{
        color: #5EEAD4;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 2px;
        margin-bottom: 12px;
    }}

    .hero-title {{
        color: #FFFFFF;
        font-size: 32px;
        line-height: 1.25;
        font-weight: 800;
        margin-bottom: 12px;
    }}

    .hero-text {{
        color: #C5D8E0;
        font-size: 14px;
        line-height: 1.7;
        max-width: 650px;
    }}

    .feature-card {{
        background: {CARD};
        border: 1px solid {BORDER};
        border-radius: 16px;
        padding: 22px;
        min-height: 170px;
        margin-bottom: 12px;
    }}

    .feature-icon {{
        font-size: 27px;
        margin-bottom: 14px;
    }}

    .feature-title {{
        color: {TEXT};
        font-size: 17px;
        font-weight: 700;
        margin-bottom: 7px;
    }}

    .feature-description {{
        color: {MUTED};
        font-size: 12px;
        line-height: 1.6;
    }}

    .section-heading {{
        color: {TEXT};
        font-size: 19px;
        font-weight: 700;
        margin: 22px 0 14px 0;
    }}

    .info-panel {{
        background: {CARD};
        border: 1px solid {BORDER};
        border-radius: 14px;
        padding: 18px;
        margin-bottom: 15px;
    }}

    .info-label {{
        color: {MUTED};
        font-size: 12px;
        margin-bottom: 7px;
    }}

    .info-value {{
        color: {TEXT};
        font-size: 17px;
        font-weight: 700;
    }}

    .stTextInput input,
    .stTextArea textarea,
    .stSelectbox div[data-baseweb="select"] {{
        background: {INPUT};
        color: {TEXT};
        border-radius: 10px;
        border-color: {BORDER};
    }}

    .stButton button,
    .stDownloadButton button {{
        border-radius: 10px;
        font-weight: 600;
        border: 1px solid {BORDER};
        transition: 0.2s ease;
    }}

    .stButton button[kind="primary"] {{
        background: {TEAL_DARK};
        border-color: {TEAL_DARK};
        color: white;
    }}

    .stButton button[kind="primary"]:hover {{
        background: {TEAL};
        border-color: {TEAL};
        color: white;
    }}

    div[data-testid="stChatMessage"] {{
        background: {CARD};
        border: 1px solid {BORDER};
        border-radius: 14px;
        padding: 12px;
        margin-bottom: 10px;
    }}

    hr {{
        border-color: {BORDER};
    }}

    .footer {{
        color: {MUTED};
        font-size: 11px;
        text-align: center;
        padding: 24px 0 8px 0;
    }}

    #MainMenu, footer {{
        visibility: hidden;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------
# API HELPERS
# --------------------------------------------------

def api_get(endpoint):
    response = requests.get(
        f"{API_URL}{endpoint}",
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def api_post_json(endpoint, data):
    response = requests.post(
        f"{API_URL}{endpoint}",
        json=data,
        timeout=300,
    )
    response.raise_for_status()
    return response.json()


def api_post_file(endpoint, files, data=None):
    response = requests.post(
        f"{API_URL}{endpoint}",
        files=files,
        data=data,
        timeout=600,
    )
    response.raise_for_status()
    return response.json()


def show_api_error(error):
    st.error(f"Something went wrong: {error}")


# --------------------------------------------------
# REUSABLE PAGE HEADER
# --------------------------------------------------

def page_header(eyebrow, title, subtitle, icon):
    st.markdown(
        f"""
        <div class="eyebrow">{eyebrow}</div>
        <div class="page-title">{icon} {title}</div>
        <div class="page-subtitle">{subtitle}</div>
        """,
        unsafe_allow_html=True,
    )


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:

    st.markdown(
        """
        <div class="brand">✦ Omni<span>AI</span></div>
        <div class="brand-caption">Your local AI workspace</div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("##### WORKSPACE")

    pages = [
        "Dashboard",
        "AI Chatbot",
        "Document Assistant",
        "Article Generator",
        "Audio Transcription",
    ]

    selected_page = st.radio(
        "Navigation",
        pages,
        index=pages.index(st.session_state.page),
        label_visibility="collapsed",
    )

    st.session_state.page = selected_page

    st.markdown("---")
    st.markdown("##### PREFERENCES")

    st.toggle(
        "Dark mode",
        key="dark_mode",
    )

    st.markdown("---")

    st.markdown(
        f"""
        <div class="info-panel">
            <div class="info-label">SYSTEM</div>
            <div class="info-value">Local AI Mode</div>
            <div style="color:{TEAL};font-size:12px;margin-top:8px;">
                ● Designed for local inference
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.caption("OmniAI • Personal AI Workspace")
    

# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

if st.session_state.page == "Dashboard":

    st.markdown(
        """
        <div class="eyebrow">YOUR WORKSPACE</div>
        <div class="page-title">Welcome to OmniAI ✦</div>
        <div class="page-subtitle">
            One workspace. Four powerful AI tools. Your own local AI environment.
        </div>

        <div class="hero">
            <div class="hero-label">✦ YOUR PERSONAL AI ASSISTANT</div>
            <div class="hero-title">
                Make your everyday work<br>smarter with AI.
            </div>
            <div class="hero-text">
                Chat with AI, understand documents, create articles,
                and convert audio into text — all from one workspace.
            </div>
        </div>

        <div class="section-heading">Explore your AI workspace</div>
        """,
        unsafe_allow_html=True,
    )

    feature_data = [
        (
            "💬",
            "AI Chatbot",
            "Have conversations, ask questions, and get assistance from your local AI model.",
        ),
        (
            "📄",
            "Document Assistant",
            "Upload PDF documents and ask questions about their content.",
        ),
        (
            "✍️",
            "Article Generator",
            "Generate structured articles with your preferred language and writing style.",
        ),
        (
            "🎙️",
            "Audio Transcription",
            "Convert audio recordings into readable text using Whisper.",
        ),
    ]

    cols = st.columns(2)

    for index, feature in enumerate(feature_data):
        icon, title, description = feature

        with cols[index % 2]:
            st.markdown(
                f"""
                <div class="feature-card">
                    <div class="feature-icon">{icon}</div>
                    <div class="feature-title">{title}</div>
                    <div class="feature-description">{description}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            if st.button(
                f"Open {title} →",
                key=f"open_{index}",
                use_container_width=True,
            ):
                st.session_state.page = title
                st.rerun()

    st.markdown(
        '<div class="section-heading">Built for your workflow</div>',
        unsafe_allow_html=True,
    )

    c1, c2, c3 = st.columns(3)

    with c1:
        st.markdown(
            '<div class="info-panel"><div class="info-label">PRIVACY</div>'
            '<div class="info-value">Local-first</div></div>',
            unsafe_allow_html=True,
        )

    with c2:
        st.markdown(
            '<div class="info-panel"><div class="info-label">TOOLS</div>'
            '<div class="info-value">4 AI features</div></div>',
            unsafe_allow_html=True,
        )

    with c3:
        st.markdown(
            '<div class="info-panel"><div class="info-label">WORKSPACE</div>'
            '<div class="info-value">One application</div></div>',
            unsafe_allow_html=True,
        )


# --------------------------------------------------
# AI CHATBOT
# --------------------------------------------------

elif st.session_state.page == "AI Chatbot":

    page_header(
        "AI WORKSPACE",
        "AI Chatbot",
        "Ask questions and interact with your local AI assistant.",
        "💬",
    )

    col1, col2 = st.columns([5, 1])

    with col2:
        if st.button("＋ New chat", use_container_width=True):
            st.session_state.messages = []
            st.session_state.conversation_id = None
            st.rerun()

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    prompt = st.chat_input("Message OmniAI...")

    if prompt:

        st.session_state.messages.append(
            {"role": "user", "content": prompt}
        )

        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("OmniAI is thinking..."):

                try:
                    payload = {
                        "messages": st.session_state.messages,
                        "temperature": 0.7,
                        "max_tokens": 1024,
                    }

                    if st.session_state.conversation_id:
                        payload["conversation_id"] = (
                            st.session_state.conversation_id
                        )

                    result = api_post_json(
                        "/api/chat",
                        payload,
                    )

                    answer = result["reply"]

                    st.session_state.conversation_id = (
                        result.get("conversation_id")
                    )

                    st.markdown(answer)

                    st.session_state.messages.append(
                        {"role": "assistant", "content": answer}
                    )

                except RequestException as error:
                    show_api_error(error)

                except (KeyError, ValueError) as error:
                    show_api_error(error)


# --------------------------------------------------
# DOCUMENT ASSISTANT
# --------------------------------------------------

elif st.session_state.page == "Document Assistant":

    page_header(
        "DOCUMENT WORKSPACE",
        "Document Assistant",
        "Upload a PDF, understand its content, and ask questions.",
        "📄",
    )

    st.markdown(
        '<div class="section-heading">Upload your document</div>',
        unsafe_allow_html=True,
    )

    uploaded_file = st.file_uploader(
        "Choose a PDF file",
        type=["pdf"],
        help="Upload a PDF to add it to your local document library.",
    )

    if uploaded_file is not None:

        if st.button("Upload PDF", type="primary"):

            try:
                with st.spinner("Processing and indexing your document..."):

                    result = api_post_file(
                        "/api/documents/upload",
                        files={
                            "file": (
                                uploaded_file.name,
                                uploaded_file.getvalue(),
                                "application/pdf",
                            )
                        },
                    )

                st.success(
                    f"Document uploaded: {result.get('filename', uploaded_file.name)}"
                )

                st.rerun()

            except RequestException as error:
                show_api_error(error)

    st.markdown("---")

    st.markdown(
        '<div class="section-heading">Your document library</div>',
        unsafe_allow_html=True,
    )

    try:
        documents_result = api_get("/api/documents")
        documents = documents_result.get("documents", [])

        if documents:
            document_options = {
                doc.get("filename", doc["id"]): doc["id"]
                for doc in documents
            }

            selected_name = st.selectbox(
                "Select a document",
                list(document_options.keys()),
            )

            selected_document_id = document_options[selected_name]

            st.caption(f"{len(documents)} document(s) in your library")

            question = st.text_area(
                "Ask a question about this document",
                placeholder="Example: Summarise the main points of this PDF...",
                height=110,
            )

            if st.button("Ask Document", type="primary"):

                if not question.strip():
                    st.warning("Please enter a question first.")

                else:
                    try:
                        with st.spinner("Reading your document..."):

                            result = api_post_file(
                                "/api/documents/ask",
                                files={},
                                data={
                                    "question": question,
                                    "document_id": selected_document_id,
                                },
                            )

                        st.markdown("### Answer")
                        st.markdown(result.get("answer", "No answer returned."))

                        sources = result.get("sources", [])
                        source_pages = result.get("source_pages", [])

                        if sources or source_pages:
                            with st.expander("View document sources"):
                                if source_pages:
                                    st.write("Source pages:", source_pages)

                                if sources:
                                    st.write(sources)

                    except RequestException as error:
                        show_api_error(error)

            with st.expander("Manage documents"):
                for doc in documents:
                    name = doc.get("filename", "Unnamed document")
                    doc_id = doc.get("id")

                    st.write(name)

                    if st.button(
                        f"Delete {name}",
                        key=f"delete_{doc_id}",
                    ):
                        try:
                            response = requests.delete(
                                f"{API_URL}/api/documents/{doc_id}",
                                timeout=30,
                            )
                            response.raise_for_status()
                            st.success("Document deleted.")
                            st.rerun()

                        except RequestException as error:
                            show_api_error(error)

        else:
            st.info("Your document library is empty. Upload a PDF to get started.")

    except RequestException as error:
        show_api_error(error)


# --------------------------------------------------
# ARTICLE GENERATOR
# --------------------------------------------------

elif st.session_state.page == "Article Generator":

    page_header(
        "CONTENT WORKSPACE",
        "Article Generator",
        "Create informative and engaging articles with AI.",
        "✍️",
    )

    with st.form("article_form"):

        topic = st.text_input(
            "Article topic",
            placeholder="Example: The future of Artificial Intelligence",
        )

        audience = st.text_input(
            "Target audience",
            value="General readers",
        )

        col1, col2 = st.columns(2)

        with col1:
            language = st.selectbox(
                "Language",
                ["English", "German"],
            )

            style = st.selectbox(
                "Writing style",
                [
                    "Informative",
                    "Conversational",
                    "Professional",
                    "Persuasive",
                    "Academic",
                    "Narrative",
                ],
            )

        with col2:
            length = st.selectbox(
                "Article length",
                ["short", "medium", "long"],
                index=1,
            )

        generate = st.form_submit_button(
            "Generate Article ✨",
            type="primary",
            use_container_width=True,
        )

    if generate:

        if not topic.strip():
            st.warning("Please enter an article topic.")

        else:
            try:
                with st.spinner("Creating your article..."):

                    result = api_post_json(
                        "/api/articles/generate",
                        {
                            "topic": topic,
                            "audience": audience,
                            "language": language,
                            "style": style,
                            "length": length,
                        },
                    )

                article = result.get("article", "")

                st.success("Your article is ready!")

                st.markdown("### Generated article")
                st.markdown(article)

                st.download_button(
                    "Download article",
                    data=article,
                    file_name="omniai_article.txt",
                    mime="text/plain",
                    use_container_width=True,
                )

            except RequestException as error:
                show_api_error(error)


# --------------------------------------------------
# AUDIO TRANSCRIPTION
# --------------------------------------------------

elif st.session_state.page == "Audio Transcription":

    page_header(
        "AUDIO WORKSPACE",
        "Audio Transcription",
        "Convert recordings into text with your local Whisper model.",
        "🎙️",
    )

    st.markdown(
        '<div class="section-heading">Upload your audio</div>',
        unsafe_allow_html=True,
    )

    audio_file = st.file_uploader(
        "Choose an audio file",
        type=["wav", "mp3", "m4a", "flac", "ogg", "webm", "mp4"],
        help="Supported formats: WAV, MP3, M4A, FLAC, OGG, WEBM and MP4.",
    )

    language_options = {
        "Auto detect": "",
        "English": "en",
        "German": "de",
        "Hindi": "hi",
        "French": "fr",
        "Spanish": "es",
    }

    selected_language = st.selectbox(
        "Audio language",
        list(language_options.keys()),
    )

    if audio_file is not None:

        st.audio(audio_file)

        if st.button(
            "Transcribe Audio ✨",
            type="primary",
            use_container_width=True,
        ):

            try:
                with st.spinner(
                    "Transcribing audio. This may take a little time..."
                ):

                    result = api_post_file(
                        "/api/audio/transcribe",
                        files={
                            "file": (
                                audio_file.name,
                                audio_file.getvalue(),
                                audio_file.type or "application/octet-stream",
                            )
                        },
                        data={
                            "language": language_options[selected_language]
                        },
                    )

                transcription = result.get("text", "")

                st.success("Transcription completed!")

                st.markdown("### Transcription result")

                st.text_area(
                    "Your transcribed text",
                    value=transcription,
                    height=250,
                )

                col1, col2 = st.columns(2)

                with col1:
                    st.download_button(
                        "Download transcription",
                        data=transcription,
                        file_name="omniai_transcription.txt",
                        mime="text/plain",
                        use_container_width=True,
                    )

                with col2:
                    st.button(
                        "Transcription completed ✓",
                        disabled=True,
                        use_container_width=True,
                    )

                st.caption(
                    f"Detected language: {result.get('language_name', 'Not available')} "
                    f"• Duration: {result.get('duration_seconds', 'Not available')} seconds"
                )

            except RequestException as error:
                show_api_error(error)


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.markdown(
    """
    <div class="footer">
        ✦ OmniAI &nbsp;|&nbsp; Your personal local AI workspace
    </div>
    """,
    unsafe_allow_html=True,
)
