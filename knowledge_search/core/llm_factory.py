import logging
from typing import Optional, Union, Dict

from langchain_core.language_models import BaseChatModel
from langchain.chat_models import init_chat_model
from omegaconf import OmegaConf, DictConfig


logger = logging.getLogger(__name__)


class LLMFactory:

    @staticmethod
    def create(
        model: Optional[str] = None,
        model_provider: Optional[str] = None,
        temperature: float = 0,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        **kwargs
    ) -> BaseChatModel:
        """Initialize LLM client with model parameters.

        Args:
            model: Model name (e.g., 'gpt-4', 'claude-3-5-sonnet-20241022')
            model_provider: Provider name (e.g., 'openai', 'anthropic', 'ollama')
            temperature: Temperature for model responses (default: 0)
            base_url: Custom base URL for API endpoint
            api_key: Custom API key
            llm: Pre-configured LLM instance (if provided, other params ignored)
            **kwargs: Additional parameters passed to init_chat_model

        Raises:
            ValueError: If neither llm nor model is provided
        """
        if model is None:
            model = "claude-3-5-sonnet-20241022"
            model_provider = model_provider or "anthropic"

        config_kwargs = {
            "model": model,
            "model_provider": model_provider,
            "temperature": temperature,
            **kwargs
        }

        if base_url is not None:
            config_kwargs["base_url"] = base_url

        if api_key is not None:
            config_kwargs["api_key"] = api_key
        elif base_url is not None and model_provider == "openai":
            config_kwargs["api_key"] = "dummy-key-for-vllm"
        # Initialize the model
        llm = init_chat_model(**config_kwargs)
        return llm

    @classmethod
    def from_config(cls, config: Union[Dict, DictConfig, object]) -> BaseChatModel:
        """Initialize LLM client from WorkflowConfig.

        This is a convenience method that extracts LLM parameters from
        WorkflowConfig and creates an LLMFactory instance.
        """
        # Normalize the incoming config into a plain dict so .pop is safe.
        # Support already-dict configs, OmegaConf objects, and plain Python objects.
        if isinstance(config, dict):
            llm_config = dict(config)
        elif isinstance(config, DictConfig):
            llm_config = OmegaConf.to_container(config, resolve=True)
            assert isinstance(llm_config, dict)
        else:
            raise ValueError("Unsupported config type for LLMFactory.from_config")

        return cls.create(
            model=llm_config.pop("model_name", None),
            model_provider=llm_config.pop("provider", None),
            base_url=llm_config.pop("base_url", None),
            api_key=llm_config.pop("api_key", None),
            **llm_config,
        )