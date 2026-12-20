# Seller Tally Indonesia

This project builds short Indonesian affiliate tutorials from filming exercises, live schedules and commission simulations. Its outputs are a daily JSON lesson, a 20-second vertical MP4 and a 2:3 teaching card. All numbers are examples. The renderer uses original typography layouts and an original synthesized jingle. No paid model, media host or advertising service is used.

## Preview

Install Python 3.10+, Pillow, FFmpeg and DejaVu Sans on Linux. Run from this directory.

```sh
python3 -m unittest -v test_studio
python3 lessons.py 2026-12-21
python3 render.py 2026-12-21
python3 render.py 2026-12-21 --layout
```

The last command checks text fitting over the first 365 days. Generated files are under daily/YYYY-MM-DD. Never commit credentials or raw API responses.

## Delivery

The main branch runs on a standard public GitHub Actions runner. At 17.37 and 18.37 Jakarta time it builds and checks the day's edition and attempts to queue it for 19.00 WIB. The second run reconciles pending work. At 20.23 it checks Buffer status. GitHub schedules can be delayed. Late scheduled jobs do not backfill missed dates.

- **preview** builds media without a credential.
- **sample** verifies the yearly layout and publishes the launch lesson JSON to this repository once. It cannot access Buffer.
- **check** reads the connected channels and queues and checks landing pages. It does not upload or schedule.
- **publish** requires the same gates as scheduled delivery. After the target time this explicit recovery mode shares immediately.
- **status** reads the day's queue and reports status without posting.

Publishing requires the repository Actions secret BUFFER_API_KEY with account:read, posts:read, posts:write and assets:write, and the variable PUBLISH_ENABLED set to yes. Disable that variable to stop new deliveries. Already scheduled posts must be managed in Buffer. Credentials belong in GitHub Secrets only. No workflow runs on pull requests.

The publisher verifies the approved account and board, uploads media to Buffer, and writes a per-channel claim to editions/ before the create request. Retained public data consists of lesson content and coarse delivery state. An uncertain submission blocks automatic resubmission. Inspect the corresponding post in Buffer before manually resolving any claim. A Buffer sent status does not establish that moderation is complete, or that anyone visited or bought anything.

[Seller Tally](https://seller-tally.frostydill19.chatgpt.site/#indonesia) · [Buffer API](https://developers.buffer.com/guides/posts-and-scheduling.html)

## Feedback

The automation reads Buffer with a separate BUFFER_INSIGHTS_KEY (account:read, posts:read, insights:read) and authenticates to the Seller Tally site with TALLY_METRICS_KEY. Only the site stores the campaign report. No user identifiers, raw financial results or API responses belong in this repository. The site returns only allowed format names. Manual probe checks the read path. Manual check also refreshes the private report and renders the next edition without posting.

Each TikTok tutorial after launch has a short code that opens its specific tool from the Indonesian section of the home page. Pinterest links identify the edition through campaign parameters. Each channel uses its own mix of demos, live rundowns, valid orders and live targets. If feedback is unavailable, the normal calendar continues. A committed edition is immutable across retries. New editions check the last 60 editions for reused copy.
