from pyexpat import model
from langchain.chat_models import init_chat_model
from langchain.tools import tool

from dotenv import load_dotenv
from core.llm_factory import LLMFactory
import ast, operator, os

load_dotenv()

llm = init_chat_model(
    model="Qwen/Qwen3-VL-30B-A3B-Thinking",
    model_provider="openai",
    base_url="http://118.195.243.124:8000/v1"
)

llm = LLMFactory.create(
    model="Qwen/Qwen3-VL-30B-A3B-Thinking", 
    model_provider="openai", 
    base_url="http://118.195.243.124:8000/v1"
)


@tool
def get_weather(location: str) -> str:
    """Get the weather at a location."""
    return f"It's sunny in {location}."


llm = llm.bind_tools([get_weather])

response = llm.invoke("What's the weather like in Boston?")

tool_classes = [get_weather]
llm = llm.bind_tools(tool_classes)

for tool_call in response.tool_calls:
    # View tool calls made by the model
    print(f"Tool: {tool_call['name']}")
    print(f"Args: {tool_call['args']}")


# # test the llm
# response = llm.invoke(
#     input=[
#         {"role": "user", "content": "Explain the theory of relativity in simple terms."}
#     ], tool_choice="none"
# )
# print(response)