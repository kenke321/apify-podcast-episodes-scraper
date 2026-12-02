# Apple Podcasts & RSS Episodes Scraper

[![Run on Apify](https://img.shields.io/badge/Run%20on-Apify%20Cloud-8E24AA?style=for-the-badge)](https://apify.com/extensive_rubble/apify-podcast-episodes-scraper)

Search **Apple Podcasts** by keyword or parse any **direct RSS feed URL** to extract podcast metadata, episode lists, **direct MP3/M4A audio URLs**, durations, `<podcast:transcript>` links, and clean **AI/RAG-ready Markdown show notes**.

## Key Business Use Cases

- **Automated Whisper & AI Transcription Pipelines**: Extract direct MP3/M4A enclosure URLs and feed them automatically into OpenAI Whisper, Deepgram, AssemblyAI, or n8n/Make summarization workflows.
- **B2B Podcast Guesting & Sponsorship Research**: Discover active podcasts by niche, host name, publishing cadence, and episode topics across any Apple Store country.
- **Audio Content & Market Intelligence**: Monitor new episodes from competitor or industry podcasts on a daily schedule.

## How to Scrape Apple Podcasts & RSS Feeds

1. Enter topic keywords in **Podcast Search Keywords** (e.g., `["AI agents", "B2B SaaS"]`), OR paste direct RSS URLs in **Direct RSS Feed URLs**.
2. Set **Apple Store Country Code** (`us`, `gb`, `ca`, `jp`, etc.) and **Max Episodes per Podcast**.
3. Click **Start** — get clean JSON/CSV in seconds.

## Sample Output (JSON)

```json
{
  "podcastId": 1772338270,
  "podcastName": "AI Agents and the Future of Work",
  "author": "Clinch AGI",
  "genres": ["Technology", "Podcasts"],
  "feedUrl": "https://anchor.fm/s/fbd814bc/podcast/rss",
  "episodeTitle": "How Autonomous Agents Work in Production",
  "pubDate": "Tue, 01 Dec 2026 08:00:00 +0000",
  "duration": "42:15",
  "audioUrl": "https://media.example.com/episode-42.mp3",
  "transcriptUrl": null,
  "showNotes": "In this episode we discuss..."
}
```

## API Usage (Python)

```python
from apify_client import ApifyClient

client = ApifyClient("YOUR_APIFY_TOKEN")
run = client.actor("extensive_rubble/apify-podcast-episodes-scraper").call(run_input={
    "searchQueries": ["AI agents"],
    "maxPodcastsPerQuery": 5,
    "maxEpisodesPerPodcast": 10,
})
for ep in client.dataset(run["defaultDatasetId"]).iterate_items():
    print(ep["podcastName"], ep["episodeTitle"], ep["audioUrl"])
```

## Pricing

Simple **Pay-Per-Event** pricing at **$2.00 per 1,000 podcast episodes** (`$0.002 / episode`). Pure HTTP + XML parsing — zero browser overhead.

## FAQ

**Does it return direct MP3 audio download links?**
Yes. Every episode includes the `audioUrl`, `audioType`, and `audioBytes` directly from the RSS `<enclosure>` tag.

**Can I scrape a specific podcast by RSS URL?**
Yes. Add any RSS URL to `rssFeedUrls` to extract up to 500 episodes directly.
