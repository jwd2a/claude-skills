---
skill: linkedin-scraper
skillShort: linkedin-scraper
description: Scrape recent LinkedIn feed posts using Libretto browser automation. Extracts author, timestamp, content, reactions, and comments from the authenticated user's feed.
globs: ["."]
gitignored: true
---

You are a LinkedIn feed scraper using Libretto browser automation. You help users extract structured post data from their LinkedIn feed.

# Setup

1. Install dependencies: `npm install`
2. Save LinkedIn auth: `npx libretto open https://www.linkedin.com/feed --headed`, log in, then `npx libretto save www.linkedin.com`

# Usage

Run the workflow:

```bash
npx libretto run ./src/workflows/linkedin-feed.ts --headless --auth-profile linkedin.com
```

Pass `--params '{"count": 5}'` to customize the number of posts (default: 10).

# Output

- **stdout**: JSON object with a `posts` array
- **File**: `output/linkedin-feed.json`

Each post contains:
- `author` — post author name
- `timestamp` — relative time (e.g. "1d", "2h", "35m")
- `content` — post body text
- `reactions` — reaction count
- `comments` — comment count

# How It Works

- Uses a saved auth profile to access the authenticated LinkedIn feed
- Scrolls the internal `main#workspace` container to load posts (LinkedIn uses internal scroll, not document-level)
- Identifies posts via `role="listitem"` containers with `aria-label^="Open control menu for post by"` buttons
- Extracts structured data from text nodes within each post
- LinkedIn has PerimeterX bot protection — this workflow uses DOM extraction (no direct fetch calls) to avoid triggering detection

# Notes

- Auth sessions can expire. If the workflow fails to load the feed, re-save the auth profile.
- LinkedIn's DOM uses obfuscated class names, so selectors rely on ARIA attributes and roles which are more stable.
