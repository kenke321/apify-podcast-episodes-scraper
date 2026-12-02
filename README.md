# Apple Podcasts & RSS Episodes Scraper

Search **Apple Podcasts** by keyword or pass any **direct RSS feed URL** to extract podcast metadata, episode lists, **direct MP3/M4A audio URLs**, durations, transcript links (`<podcast:transcript>`), and clean **AI/RAG-ready show notes**.

## Why use this Podcast Scraper?

- **AI Transcription & Whisper Pipelines**: Get direct MP3/M4A enclosure URLs and episode metadata ready to feed straight into Whisper, AssemblyAI, or LLM summarization workflows (n8n, Make, Zapier).
- **B2B Guest & Sponsorship Prospecting**: Find niche podcasts by topic, host, publishing frequency, and episode show notes.
- **Ultra-Fast & Zero-Proxy**: Uses Apple's directory API + direct RSS XML parsing with zero headless browser overhead.

## Sample Output (JSON)

```json
{
  "podcastId": 1783076120,
  "podcastName": "AI Agents Podcast",
  "author": "Demetri Panici",
  "feedUrl": "https://feeds.example.com/ai-agents",
  "episodeTitle": "How Autonomous Agents Work in Production",
  "pubDate": "Tue, 01 Dec 2026 08:00:00 +0000",
  "duration": "42:15",
  "audioUrl": "https://media.example.com/episode-42.mp3",
  "transcriptUrl": null,
  "showNotes": "In this episode we discuss..."
}
```

## Pricing

Simple **Pay-Per-Event** pricing — you only pay for each podcast episode extracted.
