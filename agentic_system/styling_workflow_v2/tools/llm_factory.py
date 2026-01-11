"""
Styling Workflow LLM Factory

专门用于 styling_workflow 的 LLM 工厂类，继承自核心 LLMFactory。
支持 iflow API 和其他兼容 OpenAI 格式的 API。
"""

import os
import logging
from typing import Optional
from pathlib import Path
import sys

# 添加项目根目录到路径
project_root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(project_root))

from core.llm_factory import LLMFactory as BaseLLMFactory
from langchain_core.language_models import BaseChatModel

logger = logging.getLogger(__name__)


class StylingLLMFactory(BaseLLMFactory):
    """
    Styling Workflow 专用的 LLM Factory

    预配置了多个 LLM 提供商的默认设置，支持快速创建 LLM 实例。
    支持的模型：
    - Gemini 3 (默认): google/gemini-3-pro-preview-free via ZenMux
    - GLM-4.6: glm-4.6 via iflow
    """

    # iflow API 配置 (与主 workflow 保持一致)
    IFLOW_BASE_URL = "https://apis.iflow.cn/v1/chat/completions"
    IFLOW_MODEL = "qwen3-vl-plus"
    IFLOW_API_KEY = "sk-be8920a7e1d23bcb364799cff3067bda"

    # Gemini 3 配置 (默认)
    GEMINI_BASE_URL = "https://zenmux.ai/api/v1"
    GEMINI_MODEL = "google/gemini-3-pro-preview-free"
    GEMINI_API_KEY = "sk-ai-v1-22443c878ab6495bc74347d827b262ded550d80be75f429ec42b4efc51f1d907"

    # 默认使用 Gemini 3
    DEFAULT_BASE_URL = GEMINI_BASE_URL
    DEFAULT_MODEL = GEMINI_MODEL
    DEFAULT_PROVIDER = "openai"  # 兼容 OpenAI 格式
    DEFAULT_API_KEY = GEMINI_API_KEY

    @classmethod
    def create_iflow_llm(
        cls,
        model: str = IFLOW_MODEL,
        api_key: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 200000,
        **kwargs
    ) -> BaseChatModel:
        """
        创建 iflow API 的 LLM 实例 (GLM-4.6)

        Args:
            model: 模型名称，默认为 "glm-4.6"
            api_key: API 密钥，如果不提供则从环境变量 IFLOW_API_KEY 读取
            temperature: 温度参数，默认 0.7
            max_tokens: 最大 token 数，默认 200000
            **kwargs: 其他传递给 init_chat_model 的参数

        Returns:
            BaseChatModel: LangChain 兼容的聊天模型实例

        Raises:
            ValueError: 如果未提供 api_key 且环境变量中也没有
        """
        # 获取 API key（优先级：参数 > 环境变量 > 硬编码默认值）
        if api_key is None:
            api_key = os.getenv("IFLOW_API_KEY")
            if api_key is None:
                api_key = cls.IFLOW_API_KEY
                logger.info("Using hardcoded iflow API key (not recommended for production)")

        logger.info(f"Creating iflow LLM with model: {model}")

        # 调用父类的 create 方法
        return cls.create(
            model=model,
            model_provider=cls.DEFAULT_PROVIDER,
            base_url=cls.IFLOW_BASE_URL,
            api_key=api_key,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )

    @classmethod
    def create_gemini_llm(
        cls,
        model: str = GEMINI_MODEL,
        api_key: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 200000,
        **kwargs
    ) -> BaseChatModel:
        """
        创建 Gemini 3 API 的 LLM 实例 (via ZenMux)

        Args:
            model: 模型名称，默认为 "google/gemini-3-pro-preview-free"
            api_key: API 密钥，如果不提供则从环境变量 ZENMUX_API_KEY 读取
            temperature: 温度参数，默认 0.7
            max_tokens: 最大 token 数，默认 200000
            **kwargs: 其他传递给 init_chat_model 的参数

        Returns:
            BaseChatModel: LangChain 兼容的聊天模型实例

        Raises:
            ValueError: 如果未提供 api_key 且环境变量中也没有
        """
        # 获取 API key（优先级：参数 > 环境变量 > 硬编码默认值）
        if api_key is None:
            api_key = os.getenv("ZENMUX_API_KEY")
            if api_key is None:
                api_key = cls.GEMINI_API_KEY
                logger.info("Using hardcoded Gemini API key (not recommended for production)")

        logger.info(f"Creating Gemini LLM with model: {model}")

        # 调用父类的 create 方法
        return cls.create(
            model=model,
            model_provider=cls.DEFAULT_PROVIDER,
            base_url=cls.GEMINI_BASE_URL,
            api_key=api_key,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )

    @classmethod
    def create_default(cls, **kwargs) -> BaseChatModel:
        """
        使用默认配置创建 LLM 实例

        这是一个便捷方法，默认使用 iflow GLM-4.6 API 配置。

        Args:
            **kwargs: 传递给 create_iflow_llm 的参数

        Returns:
            BaseChatModel: LLM 实例
        """
        return cls.create_iflow_llm(**kwargs)


def test_llm():
    """测试 LLM 调用"""
    # 尝试加载环境变量（可选）
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        logger.info("dotenv not available, using existing environment variables")

    print("=" * 80)
    print("Testing Styling LLM Factory")
    print("=" * 80)

    # 测试 Gemini (默认)
    print("\n" + "=" * 80)
    print("Test 1: Gemini 3 (Default)")
    print("=" * 80)
    try:
        print("\n[1.1] Creating Gemini LLM instance...")
        llm_gemini = StylingLLMFactory.create_default()
        print(f"✓ Gemini LLM instance created: {type(llm_gemini)}")

        print("\n[1.2] Testing Gemini LLM call...")
        test_message = "你是什么模型啊？"
        print(f"Input: {test_message}")

        response = llm_gemini.invoke(test_message)
        print(f"\n✓ Gemini Response received:")
        print("-" * 80)
        print(response.content)
        print("-" * 80)

        print("\n✅ Gemini test completed successfully!")

    except ValueError as e:
        print(f"\n❌ Error: {e}")
        print("\nPlease ensure ZENMUX_API_KEY is set in your .env file:")
        print("  ZENMUX_API_KEY=your_api_key_here")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        logger.exception("Gemini test failed")

    # 测试 iflow (GLM-4.6)
    print("\n" + "=" * 80)
    print("Test 2: iflow GLM-4.6")
    print("=" * 80)
    try:
        print("\n[2.1] Creating iflow LLM instance...")
        llm_iflow = StylingLLMFactory.create_iflow_llm(
            model="glm-4.6",
            temperature=0.7,
            max_tokens=1000
        )
        print(f"✓ iflow LLM instance created: {type(llm_iflow)}")

        print("\n[2.2] Testing iflow LLM call...")
        test_message = "你是什么模型啊？"
        print(f"Input: {test_message}")

        response = llm_iflow.invoke(test_message)
        print(f"\n✓ iflow Response received:")
        print("-" * 80)
        print(response.content)
        print("-" * 80)

        print("\n✅ iflow test completed successfully!")

    except ValueError as e:
        print(f"\n❌ Error: {e}")
        print("\nPlease ensure IFLOW_API_KEY is set in your .env file:")
        print("  IFLOW_API_KEY=your_api_key_here")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        logger.exception("iflow test failed")


if __name__ == "__main__":
    import argparse

    # 解析命令行参数
    parser = argparse.ArgumentParser(description="Test Styling LLM Factory")
    parser.add_argument(
        "--api-key",
        type=str,
        help="API key (ZENMUX_API_KEY for Gemini or IFLOW_API_KEY for GLM)"
    )
    parser.add_argument(
        "--model",
        type=str,
        default="google/gemini-3-pro-preview-free",
        help="Model name (default: google/gemini-3-pro-preview-free)"
    )
    parser.add_argument(
        "--message",
        type=str,
        default="你是什么模型啊？",
        help="Test message (default: 你是什么模型啊？)"
    )
    args = parser.parse_args()

    # 设置 API key（如果通过命令行提供）
    if args.api_key:
        # 根据模型类型设置相应的环境变量
        if "gemini" in args.model.lower():
            os.environ["ZENMUX_API_KEY"] = args.api_key
        else:
            os.environ["IFLOW_API_KEY"] = args.api_key

    # 设置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # 运行测试（会测试所有支持的模型）
    test_llm()
