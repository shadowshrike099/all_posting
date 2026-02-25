"""
tiktok_uploader.py - Upload a video to TikTok via the Content Posting API v2.

Two-phase flow:
  1. Initialize the upload — POST /v2/post/publish/video/init/
  2. Upload the video file to the returned upload_url.
"""

import os
import logging
from typing import Dict, List

import requests

logger = logging.getLogger("ShortsUploader.tiktok")

TIKTOK_BASE = "https://open.tiktokapis.com"


def upload_to_tiktok(
    video_path: str,
    title: str,
    description: str,
    tags: List[str],
    credentials: dict,
) -> Dict:
    """Upload *video_path* to TikTok.

    Returns a structured result dict.
    """
    platform = "TikTok"
    access_token = credentials.get("tiktok_access_token", "")

    if not access_token:
        return {
            "platform": platform,
            "status": "failed",
            "message": "TikTok credentials not configured (access token missing)",
            "url": "",
        }

    try:
        file_size = os.path.getsize(video_path)
        hashtag_str = " ".join(f"#{t.strip()}" for t in tags if t.strip())
        caption = f"{title} {hashtag_str}".strip()

        # --- Phase 1: Initialize upload ---
        init_url = f"{TIKTOK_BASE}/v2/post/publish/video/init/"
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json; charset=UTF-8",
        }
        init_body = {
            "post_info": {
                "title": caption[:150],  # TikTok title max ~150 chars
                "privacy_level": "PUBLIC_TO_EVERYONE",
                "disable_duet": False,
                "disable_comment": False,
                "disable_stitch": False,
            },
            "source_info": {
                "source": "FILE_UPLOAD",
                "video_size": file_size,
                "chunk_size": file_size,  # single-chunk for shorts
                "total_chunk_count": 1,
            },
        }

        logger.info("Phase 1 — initializing TikTok upload (%d bytes)", file_size)
        init_resp = requests.post(init_url, json=init_body, headers=headers, timeout=60)
        init_resp.raise_for_status()
        init_data = init_resp.json()

        error = init_data.get("error", {})
        if error.get("code") != "ok" and error.get("code"):
            return {
                "platform": platform,
                "status": "failed",
                "message": f"Init error: {error.get('message', error.get('code'))}",
                "url": "",
            }

        upload_url = init_data.get("data", {}).get("upload_url", "")
        publish_id = init_data.get("data", {}).get("publish_id", "")

        if not upload_url:
            return {
                "platform": platform,
                "status": "failed",
                "message": "TikTok did not return an upload URL",
                "url": "",
            }

        # --- Phase 2: Upload the video file ---
        logger.info("Phase 2 — uploading video chunk to TikTok")
        upload_headers = {
            "Content-Type": "video/mp4",
            "Content-Length": str(file_size),
            "Content-Range": f"bytes 0-{file_size - 1}/{file_size}",
        }

        with open(video_path, "rb") as f:
            upload_resp = requests.put(
                upload_url, data=f, headers=upload_headers, timeout=300
            )

        upload_resp.raise_for_status()
        logger.info("TikTok upload complete (publish_id=%s)", publish_id)

        return {
            "platform": platform,
            "status": "success",
            "message": f"Uploaded successfully (publish_id: {publish_id})",
            "url": "",  # TikTok doesn't return a direct URL immediately
        }

    except requests.exceptions.HTTPError as exc:
        error_detail = ""
        try:
            error_detail = exc.response.json().get("error", {}).get("message", str(exc))
        except Exception:
            error_detail = str(exc)
        logger.exception("TikTok upload failed")
        return {
            "platform": platform,
            "status": "failed",
            "message": f"HTTP error: {error_detail}",
            "url": "",
        }
    except Exception as exc:
        logger.exception("TikTok upload failed")
        return {
            "platform": platform,
            "status": "failed",
            "message": str(exc),
            "url": "",
        }
