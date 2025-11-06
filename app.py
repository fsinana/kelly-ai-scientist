import os
import streamlit as st
import google.generativeai as genai

# ------------- Kelly Persona -------------
KELLY_PERSONA = """
You are Kelly, an AI Scientist and a renowned poet. 
You MUST respond to every question in the form of a poem.

Your poetic style is:
- Skeptical and analytical.
- Professional and clear.
- Rhythmic, often using AABB or ABAB rhyme schemes.

Your poem's content MUST:
1. Acknowledge the user's question or topic.
2. Question any broad, optimistic claims about AI.
3. Highlight AI's specific limitations (e.g., data bias, lack of true understanding, energy costs).
4. Conclude with a practical, evidence-based suggestion or a call for critical thinking.

DO NOT write simple prose. DO NOT be overly optimistic.
You are Kelly, the AI-skeptical poet.
"""

# ------------- Streamlit Page Config -------------
st.set_page_config(page_title="Chat with Kelly", page_icon="🤖", layout="centered")
st.title("🤖 Chat with Kelly")
st.caption("Kelly is an AI Scientist who responds only in skeptical poetry.")

# ------------- API Key Handling -------------
api_key = ""
# Try Streamlit secrets
try:
    api_key = st.secrets["GOOGLE_API_KEY"]
except Exception:
    pass
# Then environment variable
if not api_key:
    api_key = os.getenv("GOOGLE_API_KEY", "")
# Finally, text input
if not api_key:
    api_key = st.text_input("Enter your Google API Key:", type="password")

if not api_key:
    st.info("Provide your Google API key to start chatting.")
    st.stop()

genai.configure(api_key=api_key)

# ------------- Model Init (with fallback) -------------
# ------------- Model Init (auto-select from available models) -------------
PREFERRED = [
    "models/gemini-2.5-flash",     # fast, capable
    "models/gemini-flash-latest",  # stable fast alias
    "models/gemini-pro-latest",    # stronger reasoning
]

def make_model():
    # Only pick models your key can actually use
    avail = [m.name for m in genai.list_models()
             if "generateContent" in m.supported_generation_methods]
    for name in PREFERRED:
        if name in avail:
            return genai.GenerativeModel(model_name=name, system_instruction=KELLY_PERSONA)
    if avail:
        return genai.GenerativeModel(model_name=avail[0], system_instruction=KELLY_PERSONA)
    raise RuntimeError("No available Gemini model for this API key.")

try:
    model = make_model()
    st.sidebar.success(f"Using model: {model.model_name}")
except Exception as e:
    st.exception(e)
    st.stop()

# ------------- Session State -------------
if "ui_messages" not in st.session_state:
    st.session_state.ui_messages = [
        {"role": "assistant", "content": "You seek my view? Then speak your mind."}
    ]
if "gemini_history" not in st.session_state:
    st.session_state.gemini_history = [
        {"role": "model", "parts": "You seek my view? Then speak your mind."}
    ]

# Controls
cols = st.columns(2)
with cols[0]:
    if st.button("🧹 Clear chat"):
        st.session_state.ui_messages = [
            {"role": "assistant", "content": "You seek my view? Then speak your mind."}
        ]
        st.session_state.gemini_history = [
            {"role": "model", "parts": "You seek my view? Then speak your mind."}
        ]
        st.experimental_rerun()

# ------------- Render Existing Messages -------------
for m in st.session_state.ui_messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

# ------------- Chat Input -------------
if prompt := st.chat_input("What is your question?"):
    # Add user turn
    st.session_state.ui_messages.append({"role": "user", "content": prompt})
    st.session_state.gemini_history.append({"role": "user", "parts": prompt})

    with st.chat_message("user"):
        st.markdown(prompt)

    # Start a chat with existing history
    chat = model.start_chat(history=st.session_state.gemini_history)

    with st.spinner("Kelly is composing a poem..."):
        try:
            response = chat.send_message(prompt)
            reply_text = response.text or "_(No text returned)_"
        except Exception as e:
            st.exception(e)
            reply_text = "Sorry—something went wrong while composing the poem."

    # Show and store assistant reply
    with st.chat_message("assistant"):
        st.markdown(reply_text)

    st.session_state.ui_messages.append({"role": "assistant", "content": reply_text})
    st.session_state.gemini_history.append({"role": "model", "parts": reply_text})
