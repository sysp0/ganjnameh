#!/usr/bin/env python3
"""Fetch the transcript of a YouTube video so an AI can read it and file a short note.

  python3 scripts/brain.py youtube "https://youtu.be/VIDEO_ID"

YouTube refuses transcript requests from many servers, so the script asks
Supadata (supadata.ai), which reads the captions on its own side. It asks only for
captions the video already has (mode=native) and never for Supadata's AI
transcription. The free plan gives 100 requests a month with no card on file,
so a used-up quota stops the requests instead of charging money.

The key is SUPADATA_API_KEY, from the environment or from ~/.hermes/.env.
Title and channel come from YouTube's public oEmbed endpoint and use no credit.
Every transcript is kept in local-only/youtube/, so a second run uses no credit;
delete that file to fetch it again.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import brain  # scripts/brain.py, beside this file

ROOT = brain.ROOT
CACHE = ROOT / "local-only" / "youtube"
API = "https://api.supadata.ai/v1"
HERMES_ENV = Path.home() / ".hermes" / ".env"
AGENT = "my-brain-youtube/1.0"
VIDEO_ID = re.compile(r"(?:v=|youtu\.be/|shorts/|embed/|live/|/v/)([A-Za-z0-9_-]{11})")

ERRORS = {
    401: "Supadata refused the key. Check SUPADATA_API_KEY in ~/.hermes/.env.",
    402: "Supadata says this needs a paid plan. Nothing was charged; the free plan stops here.",
    404: "Supadata cannot find this video. Is it private, removed, or a wrong link?",
    429: "The free Supadata quota (100 a month) is used up, or requests came too fast. "
         "Nothing was charged; it resets next month.",
}


def fail(message):
    sys.exit(f"error: {message}")


def video_id(link):
    link = link.strip()
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", link):
        return link
    match = VIDEO_ID.search(link)
    if not match:
        fail(f"no YouTube video id in `{link}`. Send a link like https://youtu.be/VIDEO_ID")
    return match.group(1)


def api_key():
    key = os.environ.get("SUPADATA_API_KEY", "").strip()
    if not key and HERMES_ENV.exists():
        for line in HERMES_ENV.read_text(encoding="utf-8").splitlines():
            name, sep, value = line.strip().partition("=")
            if sep and name.strip() == "SUPADATA_API_KEY":
                key = value.strip().strip('"').strip("'")
    if not key:
        fail("no SUPADATA_API_KEY. Make a free account at https://supadata.ai (no card needed), "
             "copy the API key, and add the line SUPADATA_API_KEY=... to ~/.hermes/.env.")
    return key


def get_json(url, headers=None):
    """GET a JSON URL; return (status, body). An HTTP error still returns its JSON body."""
    request = urllib.request.Request(url, headers={"User-Agent": AGENT, **(headers or {})})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        try:
            return error.code, json.load(error)
        except ValueError:
            return error.code, {}
    except (urllib.error.URLError, TimeoutError) as error:
        fail(f"could not reach {urllib.parse.urlsplit(url).netloc}: {error}")


def metadata(link):
    status, data = get_json("https://www.youtube.com/oembed?" + urllib.parse.urlencode({"url": link, "format": "json"}))
    if status != 200:
        return "unknown", "unknown"
    return data.get("title", "unknown"), data.get("author_name", "unknown")


def fetch(link, lang, key):
    query = urllib.parse.urlencode({"url": link, "lang": lang, "mode": "native", "chunkSize": 1000})
    headers = {"x-api-key": key}
    status, data = get_json(f"{API}/transcript?{query}", headers)
    if status == 202 and data.get("jobId"):
        for _ in range(40):  # a long video can come back as a job; wait up to two minutes
            time.sleep(3)
            status, data = get_json(f"{API}/transcript/{data['jobId']}", headers)
            if data.get("status") not in ("queued", "active"):
                data = data.get("result") or data
                break
        else:
            fail("Supadata is still working on this video; try again in a few minutes.")
    if data.get("error") or status == 206:
        if data.get("error") == "transcript-unavailable" or status == 206:
            fail("this video has no captions, so there is no text to read. "
                 "(Supadata's AI transcription costs money, so the script does not ask for it.)")
        fail(ERRORS.get(status) or f"Supadata answered {status}: {data.get('message') or data.get('error')}")
    if status != 200:
        fail(ERRORS.get(status) or f"Supadata answered {status}")
    return data


def stamp(milliseconds):
    seconds = int(milliseconds or 0) // 1000
    hours, rest = divmod(seconds, 3600)
    return f"{hours}:{rest // 60:02d}:{rest % 60:02d}" if hours else f"{rest // 60}:{rest % 60:02d}"


def as_text(content):
    if isinstance(content, str):
        return content.strip()
    return "\n".join(f"[{stamp(chunk.get('offset'))}] {chunk.get('text', '').strip()}" for chunk in content)


def from_cache(vid, prefs):
    """A saved transcript, if it is the best language this video has under `prefs`."""
    for path in sorted(CACHE.glob(f"{vid}.*.md")):
        text = path.read_text(encoding="utf-8")
        match = re.search(r"^language: (\S+) \(available: (.*)\)$", text, re.M)
        if not match:
            continue
        lang, available = match.group(1), [a.strip() for a in match.group(2).split(",")]
        best = next((p for p in prefs if any(a.startswith(p) for a in available)), None)
        if best is None or lang.startswith(best):
            return path, text
    return None, None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("link", help="YouTube link or 11-character video id")
    parser.add_argument("--lang", help="languages to prefer, in order, e.g. en,fa "
                        "(default: fa,en when the title is in Persian script, else en,fa)")
    args = parser.parse_args()

    vid = video_id(args.link)
    link = f"https://www.youtube.com/watch?v={vid}"
    title, channel = metadata(link)
    # The AI reads the transcript, so the spoken language beats a volunteer translation;
    # the title's script is a free guess at that language.
    default = "fa,en" if re.search(r"[؀-ۿ]", title) else "en,fa"
    prefs = [code.strip() for code in (args.lang or default).split(",") if code.strip()]
    cached, text = from_cache(vid, prefs)
    if cached:
        print(f"(from {cached.relative_to(ROOT)}; no credit used)\n")
        print(text)
        return

    key = api_key()
    data = fetch(link, prefs[0], key)
    available = data.get("availableLangs") or []
    # Supadata falls back to the first track when the asked language is missing;
    # ask once more when a later preferred language does exist.
    got = data.get("lang") or ""
    if not got.startswith(prefs[0]):
        better = next((p for p in prefs[1:] if any(a.startswith(p) for a in available)), None)
        if better and not got.startswith(better):
            data = fetch(link, better, key)

    text = as_text(data.get("content") or "")
    if not text:
        fail("the captions came back empty; the video may have no speech.")
    header = (f"title: {title}\nchannel: {channel}\nlink: {link}\n"
              f"language: {data.get('lang', '?')} (available: {', '.join(available) or '?'})\n"
              f"words: {len(text.split())}\n")
    CACHE.mkdir(parents=True, exist_ok=True)
    cached = CACHE / f"{vid}.{data.get('lang') or 'unknown'}.md"
    cached.write_text(f"{header}\n--- transcript ---\n{text}\n", encoding="utf-8")
    print(header + f"saved: {cached.relative_to(ROOT)}")
    print("next: read the transcript and file a short note with the brain-capture skill: "
          "what the video is about, then its key points.\n")
    print("--- transcript ---")
    print(text)


if __name__ == "__main__":
    main()
