"""Visualize a LeRobot dataset episode in the Rerun viewer.

Complements the MCAP export: where MCAP gives you a portable file for Foxglove,
Rerun gives you an immediate interactive timeline. Images are logged as image
streams; numeric features as scalar plots, keyed by feature name.
"""
from __future__ import annotations

import numpy as np


def _to_array(value):
    return value.numpy() if hasattr(value, "numpy") else np.asarray(value)


def _is_image(arr: np.ndarray) -> bool:
    return arr.ndim == 3 and (arr.shape[0] in (1, 3) or arr.shape[-1] in (1, 3))


def visualize(
    repo_id: str,
    *,
    root: str | None = None,
    episode: int = 0,
    max_frames: int = 200,
    save: str | None = None,
) -> int:
    """Log one episode of ``repo_id`` to Rerun. Returns frames logged.

    With ``save`` set, writes a standalone ``.rrd`` recording instead of opening
    the live viewer (useful for headless environments).
    """
    import rerun as rr
    from lerobot.datasets.lerobot_dataset import LeRobotDataset

    dataset = LeRobotDataset(repo_id, root=root)

    rr.init("lerobot_to_mcap", spawn=save is None)
    if save:
        rr.save(save)

    start = int(dataset.meta.episodes[episode]["dataset_from_index"])
    end = int(dataset.meta.episodes[episode]["dataset_to_index"])
    end = min(end, start + max_frames)

    logged = 0
    for t, i in enumerate(range(start, end)):
        sample = dataset[i]
        rr.set_time_sequence("frame", t)
        for key, value in sample.items():
            arr = _to_array(value)
            if _is_image(arr):
                img = arr.transpose(1, 2, 0) if arr.shape[0] in (1, 3) else arr
                rr.log(f"camera/{key}", rr.Image(img))
            elif not np.issubdtype(arr.dtype, np.number):
                continue  # skip strings such as the task description
            elif arr.ndim == 0:
                rr.log(f"signals/{key}", rr.Scalars(float(arr)))
            elif arr.ndim == 1 and arr.size <= 32:
                for j, v in enumerate(arr):
                    rr.log(f"signals/{key}/{j}", rr.Scalars(float(v)))
        logged += 1

    return logged
