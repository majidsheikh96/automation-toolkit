#!/usr/bin/env python3
"""Build a validated JSON job file for the JSON-based Stills Tool."""
import argparse
import json
import os
import sys

DEFAULT_PROJECT = os.environ.get("STILLS_PROJECT", "default")
DEFAULT_WEBHOOK_URL = os.environ.get("STILLS_WEBHOOK_URL", "")
DEFAULT_ROOT_FOLDER_ID = os.environ.get("STILLS_ROOT_FOLDER_ID", "")


def parse_prompts(paths):
    items = []
    seen = set()
    for p in paths:
        with open(p, "r", encoding="utf-8") as f:
            for lineno, raw in enumerate(f, 1):
                line = raw.strip()
                if not line or "|" not in line:
                    continue
                shot_id, prompt = [part.strip() for part in line.split("|", 1)]
                if "CLIP-" in prompt:
                    continue
                if not shot_id:
                    raise ValueError(f"{p}:{lineno}: empty shot ID")
                if not prompt:
                    raise ValueError(f"{p}:{lineno}: empty prompt for {shot_id}")
                if shot_id in seen:
                    raise ValueError(f"{p}:{lineno}: duplicate shot ID {shot_id!r}")
                seen.add(shot_id)
                items.append({"id": shot_id, "prompt": prompt})
    return items


def load_always_on(value):
    if os.path.isfile(value):
        return open(value, "r", encoding="utf-8").read().strip()
    return value.strip()


def validate_job(job):
    top_keys = set(job.keys())
    expected_top = {
        "project",
        "jobName",
        "aspectRatio",
        "parallel",
        "alwaysOn",
        "drive",
        "items",
    }
    if top_keys != expected_top:
        raise ValueError(f"Top-level key mismatch: {sorted(top_keys)} != {sorted(expected_top)}")
    drive_keys = set(job["drive"].keys())
    expected_drive = {
        "webhookUrl",
        "rootFolderId",
        "subfolder",
        "overwrite",
        "autoUpload",
        "skipExisting",
    }
    if drive_keys != expected_drive:
        raise ValueError(f"drive key mismatch: {sorted(drive_keys)} != {sorted(expected_drive)}")
    if not job["items"]:
        raise ValueError("items list is empty")
    ids = set()
    for idx, item in enumerate(job["items"]):
        if set(item.keys()) != {"id", "prompt"}:
            raise ValueError(f"Item {idx} has unexpected keys: {sorted(item.keys())}")
        if not isinstance(item["id"], str) or not item["id"].strip():
            raise ValueError(f"Item {idx} invalid id: {item['id']!r}")
        if not isinstance(item["prompt"], str) or not item["prompt"].strip():
            raise ValueError(f"Item {idx} ({item['id']}) has empty prompt")
        if item["id"] in ids:
            raise ValueError(f"Duplicate id: {item['id']}")
        ids.add(item["id"])


def main():
    ap = argparse.ArgumentParser(description="Generate a Stills Tool JSON job.")
    ap.add_argument("--job-name", required=True)
    ap.add_argument("--subfolder", required=True, help="e.g. 001-project-slug/visuals/stills")
    ap.add_argument("--always-on", required=True, help="Path to text file or inline rule string")
    ap.add_argument("--prompts", nargs="+", required=True, help="Prompt file(s) formatted ID | prompt")
    ap.add_argument("--out", required=True, help="Output JSON file path")
    ap.add_argument("--parallel", type=int, default=8)
    ap.add_argument("--aspect-ratio", default="16:9")
    ap.add_argument("--overwrite", action=argparse.BooleanOptionalAction, default=True)
    ap.add_argument("--auto-upload", action=argparse.BooleanOptionalAction, default=True)
    ap.add_argument("--skip-existing", action=argparse.BooleanOptionalAction, default=False)
    ap.add_argument("--project", default=DEFAULT_PROJECT)
    ap.add_argument("--webhook-url", default=DEFAULT_WEBHOOK_URL)
    ap.add_argument("--root-folder-id", default=DEFAULT_ROOT_FOLDER_ID)
    args = ap.parse_args()

    always_on = load_always_on(args.always_on)
    if not always_on:
        sys.exit("ERROR: alwaysOn rule is empty.")

    items = parse_prompts(args.prompts)
    job = {
        "project": args.project,
        "jobName": args.job_name,
        "aspectRatio": args.aspect_ratio,
        "parallel": args.parallel,
        "alwaysOn": always_on,
        "drive": {
            "webhookUrl": args.webhook_url,
            "rootFolderId": args.root_folder_id,
            "subfolder": args.subfolder,
            "overwrite": args.overwrite,
            "autoUpload": args.auto_upload,
            "skipExisting": args.skip_existing,
        },
        "items": items,
    }
    validate_job(job)

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(job, f, indent=2, ensure_ascii=False)
        f.write("\n")

    print(
        json.dumps(
            {
                "jobName": job["jobName"],
                "count": len(items),
                "subfolder": job["drive"]["subfolder"],
                "out": args.out,
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
