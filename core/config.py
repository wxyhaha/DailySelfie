"""配置管理模块"""

from dataclasses import dataclass, field
from pathlib import Path

import json


@dataclass
class Config:
    """应用配置"""
    # 输入
    input_dir: Path | None = None

    # 输出
    output_path: Path | None = None
    output_width: int = 1080
    output_height: int = 1080
    fps: int = 30
    codec: str = "mp4v"

    # 人脸检测
    min_confidence: float = 0.5
    det_size: tuple[int, int] = (640, 640)

    # 处理选项
    skip_failed: bool = True  # 跳过检测失败的帧
    interpolate_missing: bool = False  # 插值缺失帧（暂不实现）

    def to_dict(self) -> dict:
        """转换为字典"""
        data = {}
        for key, value in self.__dict__.items():
            if isinstance(value, Path):
                data[key] = str(value)
            elif isinstance(value, tuple):
                data[key] = list(value)
            else:
                data[key] = value
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "Config":
        """从字典创建配置"""
        config = cls()
        for key, value in data.items():
            if hasattr(config, key):
                attr_type = type(getattr(config, key))
                if attr_type == Path and value is not None:
                    setattr(config, key, Path(value))
                elif attr_type == tuple and isinstance(value, list):
                    setattr(config, key, tuple(value))
                else:
                    setattr(config, key, value)
        return config

    def save(self, path: Path) -> None:
        """保存配置到文件"""
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)

    @classmethod
    def load(cls, path: Path) -> "Config":
        """从文件加载配置"""
        if not path.exists():
            return cls()

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        return cls.from_dict(data)
