from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Sequence

import requests


class TelegramError(RuntimeError):
    pass


def send_images(paths: Sequence[Path], caption: str) -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        raise TelegramError(
            "TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID must be configured to send reports."
        )
    if not paths:
        raise TelegramError("No image paths were supplied to Telegram sender.")

    base_url = f"https://api.telegram.org/bot{token}"
    if len(paths) == 1:
        path = paths[0]
        try:
            with path.open("rb") as image:
                response = requests.post(
                    f"{base_url}/sendPhoto",
                    data={"chat_id": chat_id, "caption": caption},
                    files={"photo": image},
                    timeout=60,
                )
            response.raise_for_status()
            payload = response.json()
        except (OSError, requests.RequestException, ValueError) as exc:
            raise TelegramError(f"Telegram sendPhoto failed: {exc}") from exc
        if not payload.get("ok"):
            raise TelegramError(f"Telegram rejected sendPhoto: {payload}")
        print("[TELEGRAM] Sent one report image.")
        return

    # Telegram allows at most 10 media items in one media group.
    for offset in range(0, len(paths), 10):
        batch = list(paths[offset : offset + 10])
        media = []
        files = {}
        handles = []
        try:
            for index, path in enumerate(batch):
                handle = path.open("rb")
                handles.append(handle)
                key = f"photo{index}"
                item = {"type": "photo", "media": f"attach://{key}"}
                if offset == 0 and index == 0:
                    item["caption"] = caption
                media.append(item)
                files[key] = handle
            response = requests.post(
                f"{base_url}/sendMediaGroup",
                data={"chat_id": chat_id, "media": json.dumps(media, ensure_ascii=False)},
                files=files,
                timeout=90,
            )
            response.raise_for_status()
            payload = response.json()
        except (OSError, requests.RequestException, ValueError) as exc:
            raise TelegramError(f"Telegram sendMediaGroup failed: {exc}") from exc
        finally:
            for handle in handles:
                handle.close()
        if not payload.get("ok"):
            raise TelegramError(f"Telegram rejected sendMediaGroup: {payload}")
        print(f"[TELEGRAM] Sent image batch of {len(batch)}.")
