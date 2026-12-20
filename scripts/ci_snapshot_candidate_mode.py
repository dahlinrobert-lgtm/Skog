"""Fail-closed route validation for Snapshot CI and its promotion rehearsal."""
import argparse
import json
from pathlib import Path


def verify_mode(mode, serial_result, workers_result):
    expected = {"serial": ("success", "skipped"),
                "parallel": ("skipped", "success")}
    if mode not in expected or (serial_result, workers_result) != expected[mode]:
        raise ValueError("selected Snapshot route did not finish exclusively and successfully")


def read_route(path):
    def unique_keys(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate Snapshot route key")
            result[key] = value
        return result

    route = json.loads(Path(path).read_text(encoding="utf-8"),
                       object_pairs_hook=unique_keys)
    if (type(route) is not dict or set(route) != {"mode"}
            or route["mode"] not in ("parallel", "serial")):
        raise ValueError("invalid Snapshot route configuration")
    return route["mode"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    route = parser.add_mutually_exclusive_group(required=True)
    route.add_argument("--mode")
    route.add_argument("--route-file")
    parser.add_argument("--serial-result")
    parser.add_argument("--workers-result")
    args = parser.parse_args()
    if args.route_file is not None:
        if args.serial_result is not None or args.workers_result is not None:
            parser.error("route discovery does not accept job results")
        print(read_route(args.route_file))
        return
    verify_mode(args.mode, args.serial_result, args.workers_result)
    print("Selected Snapshot route prerequisite statuses verified")


if __name__ == "__main__":
    main()
