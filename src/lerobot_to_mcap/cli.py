import argparse

from .convert import convert


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="lerobot-to-mcap",
        description="Convert a LeRobot dataset into an MCAP file for Foxglove.",
    )
    parser.add_argument("repo_id", help="LeRobot dataset repo id, e.g. lerobot/pusht")
    parser.add_argument("-o", "--output", default="dataset.mcap", help="output MCAP path")
    parser.add_argument("--root", default=None, help="local dataset root (skip re-download)")
    parser.add_argument("--episodes", type=int, default=None, help="max episodes (default: all)")
    parser.add_argument("--rate-hz", type=float, default=10.0, help="playback rate for timestamps")
    parser.add_argument("--jpeg-quality", type=int, default=85, help="JPEG quality for images")
    args = parser.parse_args(argv)

    frames = convert(
        args.repo_id,
        args.output,
        root=args.root,
        episodes=args.episodes,
        rate_hz=args.rate_hz,
        jpeg_quality=args.jpeg_quality,
    )
    print(f"wrote {args.output}  ({frames} frames from {args.repo_id})")


if __name__ == "__main__":
    main()
