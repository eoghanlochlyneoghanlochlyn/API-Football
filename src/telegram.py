from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Callable, Sequence

import requests


class TelegramError(RuntimeError):
    pass


MAX_ATTEMPTS = 3
BASE_RETRY_DELAY = 2
REQUEST_TIMEOUT = 90


def _post_json(url: str, *, data: dict, files: dict, timeout: int) -> dict:
    """POST to Telegram with bounded retries for transient failures."""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = requests.post(
                url,
                data=data,
                files=files,
                timeout=timeout,
            )

            # Retry rate limits and temporary Telegram/server errors.
            if response.status_code == 429 or response.status_code >= 500:
                if attempt < MAX_ATTEMPTS:
                    retry_after = None
                    try:
                        retry_after = response.json().get("parameters", {}).get(
                            "retry_after"
                        )
                    except ValueError:
                        pass

                    delay = (
                        max(1, int(retry_after))
                        if retry_after is not None
                        else BASE_RETRY_DELAY * (2 ** (attempt - 1))
                    )
                    print(
                        f"[TELEGRAM] Temporary HTTP {response.status_code}; "
                        f"retrying in {delay}s ({attempt}/{MAX_ATTEMPTS})."
                    )
                    time.sleep(delay)
                    continue

            response.raise_for_status()
            payload = response.json()

        except (requests.RequestException, ValueError) as exc:
            if attempt == MAX_ATTEMPTS:
                raise TelegramError(
                    f"Telegram request failed after {MAX_ATTEMPTS} attempts: {exc}"
                ) from exc

            delay = BASE_RETRY_DELAY * (2 ** (attempt - 1))
            print(
                f"[TELEGRAM] Request error; retrying in {delay}s "
                f"({attempt}/{MAX_ATTEMPTS}): {exc}"
            )
            time.sleep(delay)
            continue

        if not isinstance(payload, dict):
            raise TelegramError(f"Unexpected Telegram response: {payload!r}")

        return payload

    raise TelegramError("Telegram request failed unexpectedly.")


def _send_photo(base_url: str, chat_id: str, path: Path, caption: str) -> None:
    try:
        with path.open("rb") as image:
            payload = _post_json(
                f"{base_url}/sendPhoto",
                data={"chat_id": chat_id, "caption": caption},
                files={"photo": image},
                timeout=REQUEST_TIMEOUT,
            )
    except OSError as exc:
        raise TelegramError(f"Could not read image {path}: {exc}") from exc

    if not payload.get("ok"):
        raise TelegramError(f"Telegram rejected sendPhoto: {payload}")


def send_images(
    paths: Sequence[Path],
    caption: str,
    *,
    on_images_sent: Callable[[Sequence[Path]], None] | None = None,
) -> None:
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
        _send_photo(base_url, chat_id, paths[0], caption)
        if on_images_sent:
            on_images_sent([paths[0]])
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

            payload = _post_json(
                f"{base_url}/sendMediaGroup",
                data={
                    "chat_id": chat_id,
                    "media": json.dumps(media, ensure_ascii=False),
                },
                files=files,
                timeout=REQUEST_TIMEOUT,
            )

        except OSError as exc:
            raise TelegramError(f"Could not read report image: {exc}") from exc
        finally:
            for handle in handles:
                handle.close()

        if payload.get("ok"):
            if on_images_sent:
                on_images_sent(batch)
            print(f"[TELEGRAM] Sent image batch of {len(batch)}.")
            continue

        # Telegram explicitly rejected the media group. Try sending each
        # image separately; the rejection response indicates the group failed.
        print(
            "[TELEGRAM] Media group was rejected; "
            "trying to send its images individually."
        )
        for index, path in enumerate(batch):
            image_caption = caption if offset == 0 and index == 0 else ""
            _send_photo(base_url, chat_id, path, image_caption)
            if on_images_sent:
                on_images_sent([path])

        print(f"[TELEGRAM] Sent {len(batch)} images individually.")
