from __future__ import annotations

import asyncio
import html
import re
import xml.etree.ElementTree as ET
from typing import Any

import httpx
from apify import Actor

ITUNES_SEARCH_URL = "https://itunes.apple.com/search"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, application/rss+xml, application/xml, text/xml, */*",
}

HTML_TAG_RE = re.compile(r"<[^>]+>")


def clean_text(raw: str) -> str:
    if not raw:
        return ""
    text = re.sub(r"<br\s*/?>", "\n", raw, flags=re.I)
    text = re.sub(r"</p>", "\n\n", text, flags=re.I)
    text = HTML_TAG_RE.sub("", text)
    text = html.unescape(text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def find_child_text(elem: ET.Element, local_names: list[str]) -> str:
    for child in elem:
        tag = child.tag.split("}")[-1].lower()
        if tag in local_names and child.text:
            return child.text.strip()
    return ""


def find_transcript_url(elem: ET.Element) -> str | None:
    for child in elem:
        tag = child.tag.split("}")[-1].lower()
        if tag == "transcript":
            url = child.attrib.get("url")
            if url:
                return url.strip()
    return None


async def safe_charge(event_name: str, count: int) -> None:
    if count <= 0:
        return
    try:
        if hasattr(Actor, "charge"):
            await Actor.charge(event_name=event_name, count=count)
    except Exception as exc:
        Actor.log.debug(f"PPE charge skipped/local mode ({event_name} x{count}): {exc}")


async def search_apple_podcasts(
    client: httpx.AsyncClient,
    term: str,
    country: str,
    limit: int,
) -> list[dict[str, Any]]:
    try:
        resp = await client.get(
            ITUNES_SEARCH_URL,
            params={"term": term, "country": country, "entity": "podcast", "limit": limit},
            timeout=20.0,
        )
        if resp.status_code != 200:
            return []
        data = resp.json()
        return data.get("results") or []
    except Exception as exc:
        Actor.log.warning(f"Apple Podcasts search failed for '{term}': {exc}")
        return []


async def parse_rss_episodes(
    client: httpx.AsyncClient,
    feed_url: str,
    podcast_meta: dict[str, Any],
    max_episodes: int,
    matched_query: str,
) -> list[dict[str, Any]]:
    try:
        resp = await client.get(feed_url, timeout=25.0)
        if resp.status_code != 200:
            Actor.log.warning(f"RSS HTTP {resp.status_code} for {feed_url}")
            return []
        root = ET.fromstring(resp.content)
    except Exception as exc:
        Actor.log.warning(f"RSS parse failed for {feed_url}: {exc}")
        return []

    channel = root.find("channel")
    if channel is None:
        return []

    podcast_name = podcast_meta.get("collectionName") or find_child_text(channel, ["title"])
    author = podcast_meta.get("artistName") or find_child_text(channel, ["author"])
    genres = podcast_meta.get("genres") or []
    artwork = podcast_meta.get("artworkUrl600") or podcast_meta.get("artworkUrl100") or ""

    episodes: list[dict[str, Any]] = []
    for item in channel.findall("item")[:max_episodes]:
        ep_title = find_child_text(item, ["title"])
        pub_date = find_child_text(item, ["pubdate"])
        ep_link = find_child_text(item, ["link"])
        guid = find_child_text(item, ["guid"])
        duration = find_child_text(item, ["duration"])
        raw_desc = find_child_text(item, ["encoded", "description", "summary"])
        show_notes = clean_text(raw_desc)

        audio_url = ""
        audio_type = ""
        audio_bytes = 0
        enc = item.find("enclosure")
        if enc is not None:
            audio_url = enc.attrib.get("url", "").strip()
            audio_type = enc.attrib.get("type", "").strip()
            try:
                audio_bytes = int(enc.attrib.get("length") or 0)
            except ValueError:
                audio_bytes = 0

        transcript_url = find_transcript_url(item)

        ep: dict[str, Any] = {
            "podcastId": podcast_meta.get("collectionId"),
            "podcastName": podcast_name,
            "author": author,
            "genres": genres,
            "feedUrl": feed_url,
            "artworkUrl": artwork,
            "episodeGuid": guid or ep_link or ep_title,
            "episodeTitle": ep_title,
            "episodeUrl": ep_link or podcast_meta.get("collectionViewUrl") or feed_url,
            "pubDate": pub_date,
            "duration": duration,
            "audioUrl": audio_url,
            "audioType": audio_type,
            "audioBytes": audio_bytes,
            "transcriptUrl": transcript_url,
            "showNotes": show_notes,
            "matchedQuery": matched_query,
            "markdown": (
                f"# {ep_title}\n"
                f"- **Podcast:** {podcast_name} | **Host:** {author} | **Duration:** {duration}\n"
                f"- **Published:** {pub_date} | **Audio:** {audio_url}\n\n"
                f"{show_notes}"
            ),
        }
        episodes.append(ep)

    return episodes


async def main() -> None:
    async with Actor:
        actor_input = await Actor.get_input() or {}

        queries = [
            str(q).strip() for q in (actor_input.get("searchQueries") or []) if str(q).strip()
        ]
        rss_urls = [
            str(u).strip() for u in (actor_input.get("rssFeedUrls") or []) if str(u).strip()
        ]
        country = str(actor_input.get("country") or "us").lower()[:2]
        max_podcasts = max(1, min(50, int(actor_input.get("maxPodcastsPerQuery") or 3)))
        max_episodes = max(1, min(500, int(actor_input.get("maxEpisodesPerPodcast") or 5)))

        if not queries and not rss_urls:
            queries = ["AI agents"]

        total_pushed = 0
        seen_feeds: set[str] = set()

        async with httpx.AsyncClient(headers=HEADERS, follow_redirects=True) as client:
            feed_jobs: list[tuple[str, dict[str, Any], str]] = []

            for url in rss_urls:
                if url not in seen_feeds:
                    seen_feeds.add(url)
                    feed_jobs.append((url, {}, "direct-rss"))

            for q in queries:
                Actor.log.info(f"Searching Apple Podcasts for: {q}")
                podcasts = await search_apple_podcasts(client, q, country, max_podcasts)
                for pod in podcasts:
                    f_url = str(pod.get("feedUrl") or "").strip()
                    if f_url and f_url not in seen_feeds:
                        seen_feeds.add(f_url)
                        feed_jobs.append((f_url, pod, q))

            Actor.log.info(f"Parsing {len(feed_jobs)} podcast RSS feeds...")
            for f_url, pod_meta, label in feed_jobs:
                episodes = await parse_rss_episodes(client, f_url, pod_meta, max_episodes, label)
                if episodes:
                    await Actor.push_data(episodes)
                    await safe_charge("result", len(episodes))
                    total_pushed += len(episodes)
                    Actor.log.info(
                        f"Pushed {len(episodes)} episodes from {pod_meta.get('collectionName') or f_url} "
                        f"(total={total_pushed})"
                    )
                await asyncio.sleep(0.2)

        Actor.log.info(f"Done! Total podcast episodes extracted: {total_pushed}")
