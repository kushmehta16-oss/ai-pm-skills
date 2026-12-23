---
name: app-feedback-scraper
description: Collect public feedback about an app from Reddit, Google Play and the Apple App Store into one categorised Excel workbook. Use when asked what users are saying, complaining about or requesting.
---

# App feedback scraper

## Inputs
- Product name (used as the Reddit search term)
- Google Play app ID, such as `com.example.app`
- Apple App Store numeric ID, and the store country (default `gb`)

Skip any source the user has no ID for.

## Steps
1. Install dependencies: `pip install -r scripts/requirements.txt`
2. For Reddit, check that `REDDIT_CLIENT_ID` and `REDDIT_CLIENT_SECRET` are set. Create a "script" app at https://www.reddit.com/prefs/apps if not.
3. Run the script:
   ```bash
   python scripts/scrape_feedback.py --name "Example" \
     --play-id com.example.app --apple-id 123456789 --country gb
   ```
4. Open the workbook and read the records before summarising.
5. Report the top bugs, the top feature gaps and what users praise. Give a count and a link or quote for each.

## Output
An `.xlsx` file with Summary, All Feedback, Bugs and Feature Requests sheets.

## Limits
- Categories come from keyword rules. Check a sample before quoting the counts.
- Reviews over-represent very happy and very unhappy users. Say so in the summary.
- Usernames are not collected. Do not add them.
- Name any source that failed. Never fill the gap with invented feedback.
