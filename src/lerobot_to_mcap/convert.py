"""Convert a LeRobot dataset into an MCAP file for Foxglove / any MCAP viewer.

A LeRobotDataset stores robot demonstration episodes (camera frames, state,
action) in a format that's becoming the community standard for imitation
learning. MCAP is the standard log container for robotics tooling. This bridges
the two: point it at any LeRobotDataset repo id and get an MCAP you can scrub
through in Foxglove.

Every image feature becomes a CompressedImage topic; every numeric feature
(state, action, ...) is flattened into per-channel JSON signals suitable for
Plot panels.
"""
from __future__ import annotations

import io

import numpy as np
from PIL import Image

import foxglove
from foxglove.channels import CompressedImageChannel
from foxglove.schemas import CompressedImage, Timestamp


def _to_array(value):
    return value.numpy() if hasattr(value, "numpy") else np.asarray(value)


def _is_image(arr: np.ndarray) -> bool:
    return arr.ndim == 3 and (arr.shape[0] in (1, 3) or arr.shape[-1] in (1, 3))


def _to_jpeg(arr: np.ndarray, quality: int) -> bytes:
    if arr.shape[0] in (1, 3):  # C,H,W -> H,W,C
        arr = np.transpose(arr, (1, 2, 0))
    if arr.dtype != np.uint8:
        arr = (np.clip(arr, 0.0, 1.0) * 255).astype(np.uint8)
    if arr.shape[-1] == 1:
        arr = np.repeat(arr, 3, axis=-1)
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="JPEG", quality=quality)
    return buf.getvalue()


def _discover_features(dataset, episode_index: int):
    """Inspect one frame to classify features into images vs numeric signals."""
    sample = dataset[int(dataset.meta.episodes[episode_index]["dataset_from_index"])]
    image_keys, signal_keys = [], []
    for key, value in sample.items():
        arr = _to_array(value)
        if not np.issubdtype(arr.dtype, np.number):
            continue  # skip strings such as the task description
        if _is_image(arr):
            image_keys.append(key)
        else:
            signal_keys.append(key)
    return image_keys, signal_keys


def convert(
    repo_id: str,
    output: str,
    *,
    root: str | None = None,
    episodes: int | None = None,
    rate_hz: float = 10.0,
    jpeg_quality: int = 85,
    overwrite: bool = True,
) -> int:
    """Convert ``repo_id`` into an MCAP at ``output``. Returns frames written.

    ``episodes`` limits how many episodes to export (None = all). ``rate_hz`` is
    the synthetic playback rate used for log timestamps.
    """
    from lerobot.datasets.lerobot_dataset import LeRobotDataset

    dataset = LeRobotDataset(repo_id, root=root)
    n_episodes = dataset.num_episodes if episodes is None else min(episodes, dataset.num_episodes)

    image_keys, signal_keys = _discover_features(dataset, 0)
    image_channels = {
        key: CompressedImageChannel(topic=f"/{key.replace('.', '/')}") for key in image_keys
    }
    signal_channel = foxglove.Channel(topic="/signals", message_encoding="json")

    dt_ns = int(1e9 / rate_hz)
    t_ns = 0
    written = 0

    with foxglove.open_mcap(output, allow_overwrite=overwrite):
        for ep in range(n_episodes):
            start = int(dataset.meta.episodes[ep]["dataset_from_index"])
            end = int(dataset.meta.episodes[ep]["dataset_to_index"])
            for i in range(start, end):
                sample = dataset[i]
                ts = Timestamp(sec=t_ns // 1_000_000_000, nsec=t_ns % 1_000_000_000)

                for key, channel in image_channels.items():
                    channel.log(
                        CompressedImage(
                            timestamp=ts,
                            frame_id=key,
                            data=_to_jpeg(_to_array(sample[key]), jpeg_quality),
                            format="jpeg",
                        ),
                        log_time=t_ns,
                    )

                msg = {"episode": ep}
                for key in signal_keys:
                    values = _to_array(sample[key]).ravel().tolist()
                    if len(values) == 1:
                        msg[key] = values[0]
                    else:
                        msg.update({f"{key}_{j}": v for j, v in enumerate(values)})
                signal_channel.log(msg, log_time=t_ns)

                t_ns += dt_ns
                written += 1

    return written
