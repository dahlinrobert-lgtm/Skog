"""Fail-closed route validation for the experimental Snapshot promotion rehearsal."""
import argparse


def verify_mode(mode, serial_result, workers_result):
    expected = {"serial": ("success", "skipped"),
                "parallel": ("skipped", "success")}
    if mode not in expected or (serial_result, workers_result) != expected[mode]:
        raise ValueError("selected Snapshot route did not finish exclusively and successfully")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", required=True)
    parser.add_argument("--serial-result", required=True)
    parser.add_argument("--workers-result", required=True)
    args = parser.parse_args()
    verify_mode(args.mode, args.serial_result, args.workers_result)
    print("Selected Snapshot route prerequisite statuses verified")


if __name__ == "__main__":
    main()
