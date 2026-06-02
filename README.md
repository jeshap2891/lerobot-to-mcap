# lerobot-to-mcap

Convert a [LeRobot](https://github.com/huggingface/lerobot) dataset into an
[MCAP](https://mcap.dev) file you can scrub through in
[Foxglove](https://foxglove.dev) or any MCAP-aware tool.

LeRobot datasets are becoming the community standard for storing robot
demonstration data (camera frames + state + action) for imitation learning.
MCAP is the standard log container in the robotics tooling ecosystem. There's
no clean off-the-shelf bridge between them — so when you want to *look* at what
a teleoperation episode actually recorded, frame by frame, you're stuck writing
a one-off script. This is that script, generalized.

![Frames from a PushT teleoperation episode](assets/preview.png)

*Six frames from a `lerobot/pusht` episode — the camera observations that
`lerobot-to-mcap` writes into the MCAP, alongside the state/action signals.*

Point it at any dataset repo id and you get an MCAP with:

- every image feature as a `foxglove.CompressedImage` topic (one per camera)
- every numeric feature (`observation.state`, `action`, …) flattened into
  per-channel JSON `/signals` for Plot panels

## Install

```bash
pip install lerobot-to-mcap
```

Or from source:

```bash
git clone https://github.com/jeshap2891/lerobot-to-mcap
cd lerobot-to-mcap
pip install -e .
```

## Usage

```bash
# Convert the first 3 episodes of PushT
lerobot-to-mcap lerobot/pusht --episodes 3 -o pusht.mcap

# Use an already-downloaded dataset (skip re-download)
lerobot-to-mcap lerobot/pusht --root ~/datasets/pusht -o pusht.mcap

# Whole dataset, custom playback rate
lerobot-to-mcap lerobot/aloha_sim_insertion_human --rate-hz 30 -o aloha.mcap
```

Then open the result:

```bash
mcap info pusht.mcap        # inspect channels & message counts
open -a Foxglove pusht.mcap # or: drag it into foxglove.dev
```

![A PushT MCAP open in Foxglove](assets/foxglove.png)

*The generated MCAP open in Foxglove: the `/observation/image` camera topic
(top right), every numeric feature flattened into `/signals` and plotted over
the episode timeline (center), and the decoded per-frame `/signals` values
(bottom right).*

### Visualize in Rerun

For an immediate interactive timeline (no separate viewer file), there's a
companion command backed by [Rerun](https://rerun.io):

```bash
pip install "lerobot-to-mcap[rerun]"

# Open the live viewer on one episode
lerobot-to-rerun lerobot/pusht --episode 0

# Or write a standalone .rrd recording (headless)
lerobot-to-rerun lerobot/pusht --episode 0 --save pusht.rrd
```

### As a library

```python
from lerobot_to_mcap import convert, visualize

frames = convert("lerobot/pusht", "pusht.mcap", episodes=3)
print(f"wrote {frames} frames")

visualize("lerobot/pusht", episode=0, save="pusht.rrd")
```

## Options

| Flag | Default | Description |
|------|---------|-------------|
| `repo_id` | — | LeRobot dataset repo id (positional), e.g. `lerobot/pusht` |
| `-o, --output` | `dataset.mcap` | Output MCAP path |
| `--root` | — | Local dataset root, to skip re-downloading |
| `--episodes` | all | Maximum number of episodes to export |
| `--rate-hz` | `10.0` | Playback rate used for log timestamps |
| `--jpeg-quality` | `85` | JPEG quality for encoded image frames |

## How it works

The converter inspects the first frame to classify each feature: arrays shaped
like images (`C,H,W` or `H,W,C` with 1 or 3 channels) become compressed-image
topics; remaining numeric arrays become JSON signal channels. Timestamps are
synthesized from `--rate-hz` so episodes play back at a sensible speed in the
viewer's timeline.

## Requirements

- Python ≥ 3.10
- `lerobot`, `foxglove-sdk`, `numpy`, `pillow` (installed automatically)

Decoding the video-backed image features in some datasets relies on FFmpeg. On
macOS, if image decoding fails, point the decoder at Homebrew's FFmpeg:

```bash
DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib lerobot-to-mcap lerobot/pusht -o pusht.mcap
```

## License

MIT
