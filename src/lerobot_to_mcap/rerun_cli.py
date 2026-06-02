import argparse

from .rerun_viz import visualize


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="lerobot-to-rerun",
        description="Visualize a LeRobot dataset episode in the Rerun viewer.",
    )
    parser.add_argument("repo_id", help="LeRobot dataset repo id, e.g. lerobot/pusht")
    parser.add_argument("--root", default=None, help="local dataset root (skip re-download)")
    parser.add_argument("--episode", type=int, default=0, help="episode index to visualize")
    parser.add_argument("--max-frames", type=int, default=200, help="max frames to log")
    parser.add_argument("--save", default=None, help="write a .rrd file instead of opening the viewer")
    args = parser.parse_args(argv)

    frames = visualize(
        args.repo_id,
        root=args.root,
        episode=args.episode,
        max_frames=args.max_frames,
        save=args.save,
    )
    where = args.save if args.save else "the Rerun viewer"
    print(f"logged {frames} frames from {args.repo_id} (episode {args.episode}) to {where}")


if __name__ == "__main__":
    main()
