from parse_workflow.discourse_analyzer import DiscourseAnalyzerAgent, discourse_analyzer_system_prompt
from core.llm_factory import LLMFactory
from .state import WorkflowState

from langchain.chat_models import init_chat_model

from dotenv import load_dotenv

load_dotenv()

llm = init_chat_model(
    model="Qwen/Qwen3-VL-30B-A3B-Thinking",
    model_provider="openai",
    base_url="http://118.195.243.124:8000/v1"
)


llm = init_chat_model(
    model="deepseek-chat",
    model_provider="deepseek",
)


agent = DiscourseAnalyzerAgent(model=llm)
state = WorkflowState(text="Artificial intelligence (AI) is transforming the world. It has applications in various fields such as healthcare, finance, and transportation.")
response = agent.flow(state)
print(response)

