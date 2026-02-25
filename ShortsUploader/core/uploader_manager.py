"""
uploader_manager.py - Orchestrates uploads across all selected platforms.

Each upload runs in its own daemon thread so the GUI stays responsive.
A callback function is invoked with structured status dicts so the UI
can update in real time.
"""

import logging
import threading
from typing import Callable, Dict, List

from uploaders.youtube_uploader import upload_to_youtube
from uploaders.facebook_uploader import upload_to_facebook
from uploaders.instagram_uploader import upload_to_instagram
from uploaders.tiktok_uploader import upload_to_tiktok

logger = logging.getLogger("ShortsUploader.manager")

PLATFORM_UPLOADERS = {
    "YouTube Shorts": upload_to_youtube,
    "Facebook Reels": upload_to_facebook,
    "Instagram Reels": upload_to_instagram,
    "TikTok": upload_to_tiktok,
}


def start_uploads(
    video_path: str,
    title: str,
    description: str,
    tags: List[str],
    platforms: List[str],
    credentials: dict,
    status_callback: Callable[[dict], None],
) -> None:
    """Spawn one thread per selected platform and begin uploading.

    *status_callback* receives dicts of the form::

        {"platform": "YouTube Shorts", "status": "uploading"|"success"|"failed",
         "message": "...", "url": "..."}
    """
    for platform in platforms:
        uploader_fn = PLATFORM_UPLOADERS.get(platform)
        if uploader_fn is None:
            logger.warning("Unknown platform: %s", platform)
            status_callback(
                {
                    "platform": platform,
                    "status": "failed",
                    "message": f"Unknown platform: {platform}",
                    "url": "",
                }
            )
            continue

        # Signal "uploading" before the thread starts doing real work
        status_callback(
            {
                "platform": platform,
                "status": "uploading",
                "message": "Upload in progress…",
                "url": "",
            }
        )

        thread = threading.Thread(
            target=_run_upload,
            args=(uploader_fn, platform, video_path, title, description, tags,
                  credentials, status_callback),
            daemon=True,
        )
        thread.start()
        logger.info("Started upload thread for %s", platform)


def _run_upload(
    uploader_fn,
    platform: str,
    video_path: str,
    title: str,
    description: str,
    tags: List[str],
    credentials: dict,
    status_callback: Callable[[dict], None],
) -> None:
    """Thread target — calls the platform uploader and relays its result."""
    try:
        result: Dict = uploader_fn(video_path, title, description, tags, credentials)
        status_callback(result)
    except Exception as exc:
        logger.exception("Unhandled error uploading to %s", platform)
        status_callback(
            {
                "platform": platform,
                "status": "failed",
                "message": str(exc),
                "url": "",
            }
        )
