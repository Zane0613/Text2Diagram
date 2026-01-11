from typing import Any, Dict, Optional, Sequence

from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from knowledge_search.utils.llm_output import preprocess_response


valid_agent_arg_list = [
    "middleware",
    "response_format",
    "state_schema",
    "context_schema",
    "checkpointer",
    "store",
    "interrupt_before",
    "interrupt_after",
    "debug",
    "name",
    "cache"
]


class BaseAgent:

    def __init__(
            self,
            model: BaseChatModel,
            system_prompt: Optional[str] = None,
            task_prompt: Optional[str] = None,
            tools: Optional[list[Any]] = None,
            **kwargs
        ) -> None:
        """Initialize a base agent with JSON output and validation."""
        self._model = model
        self._system_prompt = system_prompt
        self._task_prompt = task_prompt
        self._tools = tools
        self._agent = create_agent(
            model=model,
            tools=tools,
            system_prompt=system_prompt,
            **{k: v for k, v in kwargs.items() if k in valid_agent_arg_list}
        )
        self.exclude_think = kwargs.get("exclude_think", True)
        self.jsonalize_output = kwargs.get("jsonalize_output", True)

    def _build_prompt(self, variables: Dict[str, Any]) -> Dict[str, Any]:
        """Build chat messages for model call."""
        if "img_url" in variables:

            img_url = variables.pop("img_url")

            task_prompt = self._task_prompt.format(**variables)
            prompt = {
                "messages": [
                    {
                        "role": "user", 
                        "content": [
                            {
                                "type": "text",
                                "text": task_prompt
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": img_url
                                }
                            }
                        ]
                    }
                ]
            }
        
        else:
            task_prompt = self._task_prompt.format(**variables)
            prompt = {
                "messages": [
                    {"role": "user", "content": task_prompt}
                ]
            }

        return prompt

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type(Exception),
        reraise=True
    )
    def _invoke_with_retry(self, input_prompt: dict) -> Any:
        """Internal method to invoke agent with retry logic."""
        return self._agent.invoke(input_prompt)

    def invoke(self, input_dict: dict) -> Any:
        """Invoke the agent with the given input text."""
        input_prompt = self._build_prompt(input_dict)
        raw_output = self._invoke_with_retry(input_prompt)
        output = preprocess_response(raw_output, only_text=True, exclude_think=self.exclude_think, json_output=self.jsonalize_output)
        return output

    def run_safe(self, state: Any) -> Any:
        """Run the agent safely, catching exceptions and updating state."""
        try:
            return self.run(state)
        except Exception as e:
            error_msg = f"{self.__class__.__name__} failed: {str(e)}"
            # Assuming state has errors and status fields
            if hasattr(state, "errors") and isinstance(state.errors, list):
                state.errors.append(error_msg)
            if hasattr(state, "status"):
                state.status = "failed"
            return state

    def run(self, state: Any) -> Any:
        """Abstract method to be implemented by subclasses."""
        raise NotImplementedError
