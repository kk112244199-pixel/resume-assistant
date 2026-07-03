"""项目配置读取与校验。"""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


class ConfigError(ValueError):
    """配置不完整或不合法时抛出的异常。"""


@dataclass(frozen=True)
class AppConfig:
    """集中管理运行时配置，避免在业务代码中到处读取环境变量。"""

    openai_base_url: str
    openai_model: str
    openai_api_key: str
    streamlit_server_port: int = 8501

    @classmethod
    def from_env(cls, *, load_dotenv_file: bool = True) -> "AppConfig":
        """从环境变量加载配置，并在启动阶段完成校验。

        load_dotenv_file 用于控制是否自动读取本地 .env 文件。
        默认开启，方便本地运行；测试场景可关闭，避免被现有 .env 干扰。
        """

        if load_dotenv_file:
            load_dotenv()

        openai_base_url = os.getenv("OPENAI_BASE_URL", "").strip()
        openai_model = os.getenv("OPENAI_MODEL", "").strip()
        openai_api_key = os.getenv("OPENAI_API_KEY", "").strip()
        port_raw = os.getenv("STREAMLIT_SERVER_PORT", "8501").strip()

        missing_fields = [
            name
            for name, value in {
                "OPENAI_BASE_URL": openai_base_url,
                "OPENAI_MODEL": openai_model,
                "OPENAI_API_KEY": openai_api_key,
            }.items()
            if not value
        ]
        if missing_fields:
            raise ConfigError(f"缺少必需环境变量: {', '.join(missing_fields)}")

        try:
            streamlit_server_port = int(port_raw)
        except ValueError as exc:
            raise ConfigError("STREAMLIT_SERVER_PORT 必须是整数") from exc

        if not (1 <= streamlit_server_port <= 65535):
            raise ConfigError("STREAMLIT_SERVER_PORT 必须在 1 到 65535 之间")

        return cls(
            openai_base_url=openai_base_url,
            openai_model=openai_model,
            openai_api_key=openai_api_key,
            streamlit_server_port=streamlit_server_port,
        )
