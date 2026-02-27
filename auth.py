import streamlit as st
from database import verify_user, add_user, init_db

def login_page():
    st.title("🔐 Login to Skill Gap System")
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        if verify_user(username, password):
            st.session_state["logged_in"] = True
            st.session_state["username"] = username
            st.success("Login Successful!")
        else:
            st.error("Invalid username or password")

def signup_page():
    st.title("📝 Create New Account")
    username = st.text_input("Create Username")
    password = st.text_input("Create Password", type="password")

    if st.button("Sign Up"):
        if add_user(username, password):
            st.success("Account created! Please login.")
        else:
            st.error("Username already exists. Choose another one.")