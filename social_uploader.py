#!/usr/bin/env python3
"""
Direct Graph API uploader for Instagram Reels + Facebook Reels.
Uses a long-lived Page Access Token (env: FB_PAGE_ACCESS_TOKEN).
"""
import os
import time
import requests

GRAPH = "https://graph.facebook.com/v21.0"
POLL_TIMEOUT = 300  # seconds to wait for video processing
POLL_INTERVAL = 10


def _token():
    token = os.environ.get("FB_PAGE_ACCESS_TOKEN", "")
    if not token:
        raise RuntimeError("FB_PAGE_ACCESS_TOKEN not set")
    return token


def post_instagram_reel(ig_user_id, video_url, caption):
    """Publish a Reel to Instagram via container + publish flow."""
    if not ig_user_id:
        raise ValueError("INSTAGRAM_IG_USER_ID not set")
    token = _token()

    # 1. Create media container
    r = requests.post(
        f"{GRAPH}/{ig_user_id}/media",
        data={
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption,
            "access_token": token,
        },
        timeout=60,
    )
    data = r.json()
    if r.status_code >= 400:
        raise RuntimeError(f"IG container failed: {data}")
    container_id = data["id"]

    # 2. Wait for container processing
    deadline = time.time() + POLL_TIMEOUT
    while time.time() < deadline:
        status = requests.get(
            f"{GRAPH}/{container_id}",
            params={"fields": "status_code", "access_token": token},
            timeout=30,
        ).json()
        code = status.get("status_code")
        if code == "FINISHED":
            break
        if code == "ERROR":
            raise RuntimeError(f"IG container error: {status}")
        time.sleep(POLL_INTERVAL)
    else:
        raise RuntimeError("IG container timed out")

    # 3. Publish
    pub = requests.post(
        f"{GRAPH}/{ig_user_id}/media_publish",
        data={"creation_id": container_id, "access_token": token},
        timeout=60,
    ).json()
    if "id" not in pub:
        raise RuntimeError(f"IG publish failed: {pub}")
    return {"id": pub["id"]}


def post_facebook_reel(page_id, video_url, caption):
    """Publish a Reel/Video to a Facebook Page."""
    if not page_id:
        raise ValueError("FACEBOOK_PAGE_ID not set")
    token = _token()

    # Reels API: init -> upload(by url) -> finish
    init = requests.post(
        f"{GRAPH}/{page_id}/video_reels",
        data={"upload_phase": "start", "access_token": token},
        timeout=60,
    ).json()
    if "video_id" not in init:
        raise RuntimeError(f"FB reel init failed: {init}")
    video_id = init["video_id"]

    up = requests.post(
        f"{GRAPH}/{page_id}/video_reels",
        data={
            "upload_phase": "finish",
            "video_id": video_id,
            "video_url": video_url,
            "description": caption,
            "access_token": token,
        },
        timeout=120,
    ).json()
    if up.get("success") is False:
        raise RuntimeError(f"FB reel finish failed: {up}")
    return {"id": video_id, **up}
