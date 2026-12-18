import os
import requests
import streamlit as st

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8080").rstrip("/")

st.set_page_config(page_title="Company Knowledge Assistant", page_icon="📚", layout="wide")
st.title("📚 Company Knowledge Assistant")
st.caption("Upload company documents and ask questions using RAG.")

if "token" not in st.session_state:
    st.session_state.token = None
if "user" not in st.session_state:
    st.session_state.user = None

def api_headers():
    return {"Authorization": f"Bearer {st.session_state.token}"} if st.session_state.token else {}

with st.sidebar:
    st.header("Authentication")
    mode = st.radio("Mode", ["Login", "Register"], horizontal=True)
    if mode == "Login":
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        if st.button("Login", use_container_width=True):
            try:
                r = requests.post(f"{BACKEND_URL}/api/auth/login", json={"username": username, "password": password}, timeout=30)
                if r.ok:
                    data = r.json()
                    st.session_state.token = data["token"]
                    st.session_state.user = data
                    st.success(f"Logged in as {data.get('username')}")
                    st.rerun()
                else:
                    st.error(r.text)
            except Exception as e:
                st.error(f"Backend unavailable: {e}")
    else:
        username = st.text_input("Username")
        email = st.text_input("Email")
        full_name = st.text_input("Full name")
        password = st.text_input("Password", type="password")
        department = st.text_input("Department")
        if st.button("Register", use_container_width=True):
            payload = {"username": username, "email": email, "password": password, "fullName": full_name, "role": "EMPLOYEE", "department": department}
            try:
                r = requests.post(f"{BACKEND_URL}/api/auth/register", json=payload, timeout=30)
                if r.ok:
                    data = r.json(); st.session_state.token = data["token"]; st.session_state.user = data; st.success("Registered and logged in."); st.rerun()
                else: st.error(r.text)
            except Exception as e: st.error(f"Backend unavailable: {e}")

if not st.session_state.token:
    st.info("Login or register from the sidebar to continue.")
    st.stop()

user = st.session_state.user or {}
role = user.get("role", "EMPLOYEE")
st.sidebar.success(f"{user.get('fullName', user.get('username', 'User'))} ({role})")
if st.sidebar.button("Logout", use_container_width=True):
    st.session_state.token = None; st.session_state.user = None; st.rerun()

tab_chat, tab_docs = st.tabs(["💬 Ask Questions", "📄 Documents"])

with tab_chat:
    question = st.text_area("Ask a question about company documents", placeholder="What is the leave policy?", height=120)
    if st.button("Ask", type="primary") and question.strip():
        try:
            r = requests.post(f"{BACKEND_URL}/api/chat/ask", headers=api_headers(), json={"question": question}, timeout=120)
            if r.ok:
                data = r.json(); st.markdown("### Answer"); st.write(data.get("answer", ""))
                sources = data.get("sources") or []
                if sources:
                    st.markdown("### Sources")
                    for s in sources:
                        st.write(f"- {s.get('documentTitle')} — {s.get('filename')} — page {s.get('pageNumber')} — score {s.get('relevanceScore')}")
                if data.get("cached"): st.caption("Answer served from cache.")
            else: st.error(r.text)
        except Exception as e: st.error(f"Request failed: {e}")

with tab_docs:
    if role in ("ADMIN", "HR"):
        st.subheader("Upload document")
        try:
            cats = requests.get(f"{BACKEND_URL}/api/documents/categories", headers=api_headers(), timeout=30)
            categories = cats.json() if cats.ok else []
            category_names = [c.get("name") for c in categories]
        except Exception:
            category_names = []
        with st.form("upload"):
            title = st.text_input("Title")
            description = st.text_input("Description")
            category = st.selectbox("Category", category_names or ["EMPLOYEE_HANDBOOK"])
            file = st.file_uploader("PDF, TXT, DOCX or DOC", type=["pdf", "txt", "docx", "doc"])
            submitted = st.form_submit_button("Upload")
            if submitted and file is not None:
                files = {"file": (file.name, file.getvalue(), file.type or "application/octet-stream")}
                data = {"title": title or file.name, "description": description, "category": category}
                try:
                    r = requests.post(f"{BACKEND_URL}/api/documents/upload", headers=api_headers(), files=files, data=data, timeout=120)
                    if r.ok: st.success("Document uploaded. Processing will continue asynchronously.")
                    else: st.error(r.text)
                except Exception as e: st.error(f"Upload failed: {e}")
    else:
        st.info("Only ADMIN and HR users can upload documents.")

    st.subheader("Accessible documents")
    try:
        r = requests.get(f"{BACKEND_URL}/api/documents", headers=api_headers(), timeout=30)
        if r.ok:
            content = r.json().get("content", [])
            if content: st.dataframe(content, use_container_width=True)
            else: st.info("No documents available.")
        else: st.error(r.text)
    except Exception as e: st.error(f"Could not load documents: {e}")
