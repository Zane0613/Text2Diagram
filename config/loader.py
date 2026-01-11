from __future__ import annotations

import os
from typing import Any, Dict
from dotenv import load_dotenv

from omegaconf import OmegaConf, DictConfig
from hydra import compose, initialize_config_module


load_dotenv()


def load_config(
    *,
    config_name: str = "default",
    config_module: str = "config",
    env_overrides: Dict[str, str] | None = None,
) -> DictConfig:
    """Compose Hydra config from a config module with optional env overrides.

    Uses hydra.initialize_config_module to avoid relative-path issues.
    """

    if env_overrides:
        os.environ.update(env_overrides)

    with initialize_config_module(version_base=None, config_module=config_module):
        cfg = compose(config_name=config_name)
        return cfg

default_config = load_config()


if __name__ == "__main__":
    # python -m config.loader
    cfg = load_config(config_name="test", config_module="config",)
    print(OmegaConf.to_yaml(cfg))
    print(cfg.llm.api_key)

    llm_dict = OmegaConf.to_container(cfg.llm, resolve=True)
    print(llm_dict)