from __future__ import annotations

import shutil
import subprocess
from abc import ABC, abstractmethod
from pathlib import Path

from .errors import RenderError
from .models import AdSpec, RenderedAd


class VideoProvider(ABC):
    name: str

    @abstractmethod
    def render(self, spec: AdSpec, output_dir: Path) -> RenderedAd:
        raise NotImplementedError


class MockVideoProvider(VideoProvider):
    name = "mock"

    def render(self, spec: AdSpec, output_dir: Path) -> RenderedAd:
        output_dir.mkdir(parents=True, exist_ok=True)
        target = output_dir / f"{spec.id}.mp4"
        if shutil.which("ffmpeg"):
            _render_mock_with_ffmpeg(spec, target)
        else:
            target.write_bytes(b"mock video placeholder")
        return RenderedAd(ad_id=spec.id, path=str(target), provider=self.name, source_url=None)


def provider_from_name(name: str) -> VideoProvider:
    if name == "mock":
        return MockVideoProvider()
    raise RenderError(
        f"Unknown render provider: {name}. The public edition ships only a mock adapter; "
        "implement VideoProvider privately for a paid rendering service."
    )


def _render_mock_with_ffmpeg(spec: AdSpec, target: Path) -> None:
    duration = min(spec.duration_seconds, 6)
    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "lavfi",
        "-i",
        f"color=c=0x111827:s=720x1280:d={duration}:r=30",
        "-f",
        "lavfi",
        "-i",
        "sine=frequency=220:sample_rate=44100",
        "-shortest",
        "-pix_fmt",
        "yuv420p",
        "-c:v",
        "libx264",
        "-c:a",
        "aac",
        str(target),
    ]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=False)
    if result.returncode != 0:
        raise RenderError(f"Mock FFmpeg render failed for {spec.id}: {result.stderr.strip()}")


def _escape_drawtext(value: str) -> str:
    return value.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
