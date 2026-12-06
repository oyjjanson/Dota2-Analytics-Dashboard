import streamlit as st

def c_text_bold(color,text):
    st.markdown(f'<p style="color: {color};"><b>{text}</b></p>',unsafe_allow_html=True)

def c_text(color,text):
    st.markdown(f'<p style="color: {color};">{text}</p>',unsafe_allow_html=True)
