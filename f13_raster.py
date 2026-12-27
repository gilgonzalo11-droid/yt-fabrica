"""Optional Pillow illustration and silent clip export for Fábrica 13."""
from __future__ import annotations

import subprocess
from collections.abc import Callable, Iterable
from functools import lru_cache
from math import cos, sin, tau
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from media_tools import ffmpeg_executable

Point = tuple[float, float]
Size = tuple[int, int]
RGB = tuple[int, int, int]
RGBA = tuple[int, int, int, int]


def lerp(a: float, b: float, progress: float) -> float:
    return a + (b - a) * progress


def smoothstep(progress: float) -> float:
    progress = min(1.0, max(0.0, progress))
    return progress * progress * (3 - 2 * progress)


def beat(time: float, start: float, end: float) -> float:
    """Return eased progress through the interval, in the caller's clock units."""
    if end <= start:
        raise ValueError("El final del beat debe seguir al comienzo.")
    return smoothstep((time - start) / (end - start))


def cubic_path(
    start: Point, segments: Iterable[tuple[Point, Point, Point]], *, steps: int = 15,
) -> list[Point]:
    """Sample connected cubic Béziers as (control 1, control 2, end) triples."""
    if steps < 1:
        raise ValueError("Cada curva requiere al menos un paso.")
    points = [start]
    for first, second, end in segments:
        x, y = points[-1]
        for index in range(1, steps + 1):
            u = index / steps
            v = 1 - u
            a, b, c, d = v**3, 3 * v * v * u, 3 * v * u * u, u**3
            points.append((a*x + b*first[0] + c*second[0] + d*end[0],
                           a*y + b*first[1] + c*second[1] + d*end[1]))
    return points


def ellipse_arc(
    center: Point, radii: Point, *, start: float = 0, end: float = tau, steps: int = 64,
) -> list[Point]:
    """Sample an elliptical arc, including both endpoints. Angles are radians."""
    if steps < 1:
        raise ValueError("Cada arco requiere al menos un paso.")
    x, y = center
    rx, ry = radii
    return [(x + rx*cos(angle), y + ry*sin(angle)) for angle in np.linspace(start, end, steps + 1)]


def place(points: Iterable[Point], origin: Point, *, scale: float = 1, mirror: bool = False) -> list[Point]:
    x, y = origin
    horizontal = -scale if mirror else scale
    return [(x + u * horizontal, y + v * scale) for u, v in points]


def plate(
    size: Size, top: RGB, bottom: RGB, *, spot: Point = (.5, .5), strength: float = 0,
    tint: tuple[float, float, float] = (1, 1, 1), vignette: float = 0, grain: float = 0, seed: int = 0,
) -> Image.Image:
    """Build a graded RGB plate. Prepare once per shot and copy before painting."""
    width, height = size
    x = np.linspace(0, 1, width, dtype=np.float32)[None, :]
    y = np.linspace(0, 1, height, dtype=np.float32)[:, None]
    light = np.exp(-4 * (x - spot[0])**2 - 3.4 * (y - spot[1])**2) * strength
    edges = ((x - .5)**2 + 1.4 * (y - .5)**2) * vignette
    base = np.array(top, dtype=np.float32)
    gradient = base + (np.array(bottom, dtype=np.float32) - base) * (y * y * (3 - 2*y))[:, :, None]
    pixels = gradient + light[:, :, None] * np.array(tint, dtype=np.float32) - edges[:, :, None]
    if grain:
        pixels += np.random.default_rng(seed).standard_normal((height, width, 1), dtype=np.float32) * grain
    return Image.fromarray(np.clip(pixels, 0, 255).astype(np.uint8))


def composite(image: Image.Image, layer: Image.Image, at: Point = (0, 0)) -> None:
    """Composite an RGBA layer over an RGB or RGBA canvas, in place."""
    offset = (round(at[0]), round(at[1]))
    if image.mode == "RGBA":
        image.alpha_composite(layer, offset)
    else:
        image.paste(layer, offset, layer)


@lru_cache(maxsize=12)
def _glow_sprite(radius: int, color: RGBA) -> Image.Image:
    axis = np.linspace(-1, 1, radius * 2, dtype=np.float32)
    distance = axis[:, None]**2 + axis[None, :]**2
    alpha = np.clip(np.exp(-5 * distance) - .007, 0, 1) * color[3]
    sprite = Image.new("RGBA", (radius * 2, radius * 2), color[:3])
    sprite.putalpha(Image.fromarray(alpha.astype(np.uint8)))
    return sprite


def light(image: Image.Image, center: Point, radius: int, color: RGBA) -> None:
    """Composite a cached, soft colored light over the canvas."""
    if radius < 1:
        raise ValueError("El radio del halo debe ser positivo.")
    composite(image, _glow_sprite(radius, color), (center[0] - radius, center[1] - radius))


def render_clip(
    draw_frame: Callable[[int, float], Image.Image],
    output: str | Path,
    *,
    frames: int,
    size: Size,
    fps: int = 30,
    start_frame: int = 0,
    output_size: Size | None = None,
    crf: int = 22,
    threads: int = 2,
) -> Path:
    """Stream a silent H.264 clip to disk. The callback sees the global frame and seconds.

    The encoded clip starts at PTS zero. Each callback returns a complete frame at
    the drawing size, including any alpha compositing required for the final image.
    """
    if frames <= 0 or fps <= 0 or start_frame < 0:
        raise ValueError("La cantidad de fotogramas y FPS debe ser positiva, y el inicio no negativo.")
    width, height = size
    out_w, out_h = size if output_size is None else output_size
    if min(width, height, out_w, out_h) <= 0 or out_w % 2 or out_h % 2:
        raise ValueError("Los tamaños deben ser positivos y la salida yuv420p debe tener dimensiones pares.")
    if width * out_h != height * out_w:
        raise ValueError("La salida debe conservar la relación de aspecto del dibujo.")
    target = Path(output)
    if target.suffix.lower() != ".mp4":
        raise ValueError("La salida H.264 debe ser un archivo .mp4.")
    target.parent.mkdir(parents=True, exist_ok=True)
    video_filter = (
        f"scale={out_w}:{out_h}:flags=lanczos:out_color_matrix=bt709:out_range=tv,"
        "format=yuv420p,setsar=1"
    )
    with TemporaryDirectory(prefix="f13_raster_", dir=target.parent) as staging:
        partial = Path(staging) / "clip.mp4"
        command = [
            ffmpeg_executable(), "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-video_size", f"{width}x{height}",
            "-framerate", str(fps), "-i", "-", "-map", "0:v:0", "-an", "-vf", video_filter,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-threads", str(threads),
            "-colorspace", "bt709", "-color_trc", "bt709", "-color_primaries", "bt709",
            "-color_range", "tv", "-movflags", "+faststart", str(partial),
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            assert encoder.stdin is not None
            try:
                for frame in range(start_frame, start_frame + frames):
                    image = draw_frame(frame, frame / fps)
                    if image.size != size:
                        raise ValueError(f"El fotograma {frame} tiene tamaño {image.size}, se esperaba {size}.")
                    encoder.stdin.write(image.convert("RGB").tobytes())
                encoder.stdin.close()
            except BrokenPipeError as exc:
                raise RuntimeError("FFmpeg cerró la tubería de fotogramas.") from exc
            except BaseException:
                encoder.kill()
                raise
            if encoder.wait() != 0:
                raise RuntimeError("FFmpeg no pudo codificar el clip raster.")
        partial.replace(target)
    return target
