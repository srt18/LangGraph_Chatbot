import streamlit as st
from langgraph_backend import chatbot
from langchain_core.messages import HumanMessage

# config and thread_id
CONFIG = {'configurable': {'thread_id': 'thread-1'}}

# Session state -> dict -> Cummulate after enter as well
if 'message_history' not in st.session_state:
    st.session_state['message_history'] = []

#loading the conversation history
for message in st.session_state['message_history']:
    with st.chat_message(message['role']):
        st.text(message['content'])

user_input = st.chat_input('Type here:')

if user_input:

    # add the message to message history -- HUMAN
    st.session_state['message_history'].append({'role': 'user', 'content': user_input})
    with st.chat_message('user', avatar="🧑‍💻"):
        st.text(user_input)

    # AI 
    response = chatbot.invoke({'messages': [HumanMessage(content=user_input)]}, config=CONFIG)
    ai = response['messages'][-1].content
    # add the message to message history
    st.session_state['message_history'].append({'role': 'assistant', 'content': user_input})
    with st.chat_message('assistant'):
        st.text(ai)