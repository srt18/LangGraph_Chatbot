from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage, HumanMessage
from langchain_openai import ChatOpenAI
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver
from dotenv import load_dotenv

#ENv loader
load_dotenv()

class ChatState(TypedDict):
    """
    Chat state class defines the message attritubes to annotated the list of message and add them in one list
    """

    messages: Annotated[list[BaseMessage], add_messages]

#OpenAI
llm = ChatOpenAI(model='gpt-4o-mini')

def chat_node(state: ChatState) -> ChatState:
    """
    Chat node class defines the node class of the chatstate and return the invoke response of the prompt by llm.
    """

    messages = state['messages']

    response = llm.invoke(messages)

    return {'messages': [response]}

#Checkpointer
checkpointer = MemorySaver()

#Graph
graph = StateGraph(ChatState)

#Nodes
graph.add_node('chat_node', chat_node)

#Edges
graph.add_edge(START, 'chat_node')
graph.add_edge('chat_node', END)

#compile
graph.compile()

#defining the chatbot
chatbot = graph.compile(checkpointer=checkpointer)

CONFIG = {'configurable':{'thread_id': 'thread_id'}}

response = chatbot.invoke(
                {'messages': [HumanMessage(content='Hi, I am somu')]},
                config= CONFIG
            )

print(chatbot.get_state(config=CONFIG).values['messages'])
