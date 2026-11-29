import streamlit as st  
from rag_backend import chatbot, ingest_pdf, retrieve_all_threads
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
import uuid

#***************Ulility functioon*****************
def generate_thread_id():
    thread_id=uuid.uuid4()
    return thread_id

def reset_chat():
    thread_id = generate_thread_id()
    st.session_state['thread_id'] = thread_id
    add_thread(st.session_state['thread_id'])
    st.session_state['message_history'] = []

def add_thread(thread_id):
    if thread_id not in st.session_state['chat_threads']:
        st.session_state['chat_threads'].append(thread_id)
        # Initialize chat name from first message if available
        if thread_id not in st.session_state['chat_names']:
            st.session_state['chat_names'][thread_id] = None

def get_chat_name(thread_id):
    """Get or generate a display name for a chat"""
    # If a custom name exists, use it
    if st.session_state['chat_names'].get(thread_id):
        return st.session_state['chat_names'][thread_id]
    
    # Try to generate from first message
    messages = load_conversation(thread_id)
    if messages:
        for msg in messages:
            if isinstance(msg, HumanMessage):
                # Use first 50 characters of first user message as summary
                summary = msg.content[:50]
                if len(msg.content) > 50:
                    summary += "..."
                return summary
    
    # Fallback to shortened thread_id
    return str(thread_id)[:8]

def set_chat_name(thread_id, name):
    """Set a custom name for a chat"""
    st.session_state['chat_names'][thread_id] = name

def load_conversation(thread_id):
    state = chatbot.get_state(config={'configurable':{'thread_id': thread_id}})
    # Check if messages key exists in state values, return empty list if not
    return state.values.get('messages',[])

#**********Session Setup************  

if 'message_history' not in st.session_state:
    st.session_state['message_history'] = []

if 'thread_id' not in st.session_state:
    st.session_state['thread_id'] = generate_thread_id()

if 'chat_threads' not in st.session_state:
    st.session_state['chat_threads'] = retrieve_all_threads()

if 'chat_names' not in st.session_state:
    st.session_state['chat_names'] = {}

if 'editing_thread' not in st.session_state:
    st.session_state['editing_thread'] = None

if "ingested_docs" not in st.session_state:
    st.session_state["ingested_docs"] = {}

add_thread(st.session_state['thread_id'])

thread_key = str(st.session_state["thread_id"])
thread_docs = st.session_state["ingested_docs"].setdefault(thread_key, {})
threads = st.session_state["chat_threads"][::-1]
selected_thread = None

#*************Side bar UI************
st.sidebar.title('Sobot')

if st.sidebar.button('+ New Chat',  use_container_width=True):
    reset_chat()
    st.rerun()

# st.sidebar.header('Recents')
if thread_docs:
    latest_doc = list(thread_docs.values())[-1]
    st.sidebar.success(
        f"Using `{latest_doc.get('filename')}` "
        f"({latest_doc.get('chunks')} chunks from {latest_doc.get('documents')} pages)"
    )
else:
    st.sidebar.info("No PDF indexed yet.")

# 100 MB limit of uploaded files
uploaded_pdf = st.sidebar.file_uploader("Upload a PDF for this chat", 
                                        type=["pdf", "jpg", "jpeg", "png",".csv",".xlsx"], max_upload_size=100)  
if uploaded_pdf:
    if uploaded_pdf.name in thread_docs:
        st.sidebar.info(f"`{uploaded_pdf.name}` already processed for this chat.")
    else:
        with st.sidebar.status("Indexing PDF…", expanded=True) as status_box:
            summary = ingest_pdf(
                uploaded_pdf.getvalue(),
                thread_id=thread_key,
                filename=uploaded_pdf.name,
            )
            thread_docs[uploaded_pdf.name] = summary
            status_box.update(label="✅ PDF indexed", state="complete", expanded=False)

st.sidebar.subheader("Past conversations")
for thread_id in st.session_state['chat_threads'][::-1]:
    col1, col2 = st.sidebar.columns([4, 1])
    
    with col1:
        chat_name = get_chat_name(thread_id)
        if st.button(chat_name, key=f"chat_{thread_id}", use_container_width=True):
            st.session_state['thread_id'] = thread_id
            messages = load_conversation(thread_id) 
            temp_messages = []

            for msg in messages:
                if isinstance(msg, HumanMessage):
                    role='user'
                else:
                    role='assistant'
                temp_messages.append({'role': role, 'content': msg.content })
            
            st.session_state['message_history'] = temp_messages
    
    with col2:
        if st.button('✏️', key=f"edit_{thread_id}"):
            st.session_state['editing_thread'] = thread_id
    
    # Edit mode
    if st.session_state.get('editing_thread') == thread_id:
        new_name = st.sidebar.text_input(
            'Chat name:',
            value=st.session_state['chat_names'].get(thread_id, ''),
            key=f"input_{thread_id}"
        )
        col1, col2 = st.sidebar.columns(2)
        with col1:
            if st.button('Save', key=f"save_{thread_id}"):
                set_chat_name(thread_id, new_name)
                st.session_state['editing_thread'] = None
                st.rerun()
        with col2:
            if st.button('Cancel', key=f"cancel_{thread_id}"):
                st.session_state['editing_thread'] = None
                st.rerun()

#********MAIN UI**************
#loading the conversation history
for message in st.session_state['message_history']:
    with st.chat_message(message['role']):
        st.text(message['content'])

user_input = st.chat_input('Type here:')

# if user_input:

#     # add the message to message history -- HUMAN
#     st.session_state['message_history'].append({'role': 'user', 'content': user_input})
#     with st.chat_message('user', avatar="🧑‍💻"):
#         st.text(user_input)

#     # AI 
#     CONFIG = {'configurable':{'thread_id': st.session_state['thread_id']}}
#     # add the message to message history
#     # with st.chat_message('assistant'):

#     #     ai = st.write_stream(
#     #         message_chunk.content for message_chunk, metadata in chatbot.stream(
#     #             {'messages': [HumanMessage(content=user_input)]},
#     #             config= CONFIG,
#     #             stream_mode='messages'
#     #         )
#     #     )

#     # first add the message to message_history
#     with st.chat_message("assistant"):
#         def ai_only_stream():
#             for message_chunk, metadata in chatbot.stream(
#                 {"messages": [HumanMessage(content=user_input)]},
#                 config=CONFIG,
#                 stream_mode="messages"
#             ):
#                 if isinstance(message_chunk, AIMessage):
#                     # yield only assistant tokens
#                     yield message_chunk.content

#         ai_message = st.write_stream(ai_only_stream())

#     st.session_state['message_history'].append({'role': 'assistant', 'content': ai_message})


if user_input:
    # Show user's message
    st.session_state["message_history"].append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.text(user_input)

    CONFIG = {
        "configurable": {"thread_id": st.session_state["thread_id"]},
        "metadata": {"thread_id": st.session_state["thread_id"]},
        "run_name": "chat_turn",
    }

    # Assistant streaming block
    with st.chat_message("assistant"):
        # Use a mutable holder so the generator can set/modify it
        status_holder = {"box": None}

        def ai_only_stream():
            for message_chunk, metadata in chatbot.stream(
                {"messages": [HumanMessage(content=user_input)]},
                config=CONFIG,
                stream_mode="messages",
            ):
                # Lazily create & update the SAME status container when any tool runs
                if isinstance(message_chunk, ToolMessage):
                    tool_name = getattr(message_chunk, "name", "tool")
                    if status_holder["box"] is None:
                        status_holder["box"] = st.status(
                            f"🔧 Using `{tool_name}` …", expanded=True
                        )
                    else:
                        status_holder["box"].update(
                            label=f"🔧 Using `{tool_name}` …",
                            state="running",
                            expanded=True,
                        )

                # Stream ONLY assistant tokens
                if isinstance(message_chunk, AIMessage):
                    yield message_chunk.content

        ai_message = st.write_stream(ai_only_stream())

        # Finalize only if a tool was actually used
        if status_holder["box"] is not None:
            status_holder["box"].update(
                label="✅ Tool finished", state="complete", expanded=False
            )

    # Save assistant message
    st.session_state["message_history"].append(
        {"role": "assistant", "content": ai_message}
    )