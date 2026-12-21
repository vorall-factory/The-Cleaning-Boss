# The Cleaning Boss (engine on DFZ-Supercharged)

A channel for people who **own or want to start a cleaning business**: starting out, pricing and money, getting
clients, hiring and running a team, growing. Made by the team behind Eclat NYC and BookingGecko.

**Every day:** an 8-12 minute video at 5:00 AM New York + a Short at 7:00 AM (made the evening before, 9:17 PM).

## BookingGecko (owner rule)
- Every video: a "Today's Sponsor" segment tied to the topic ("Since we're talking about..., today's sponsor is BookingGecko") + a trackable link in the description and the Short
  (utm_campaign=cleaningboss, utm_content = the video's title) so you can see which videos bring sign-ups.
- About 1 video in 5 is built around a problem BookingGecko solves (no-shows, getting paid, recurring clients...).
- Comments: business owners with a problem BookingGecko solves get a useful tip + a plain-text invite, and you get
  an email for each lead.

## How a video is made
1. **Topic** - learns from cleaning-business videos with 30,000+ views; never a copy, never a repeat.
2. **Script** - an experienced owner talking to you: step-by-step, honest number ranges, scripts to copy, easy words.
3. **Pictures** - Pixabay ONLY (no AI pictures). Guardrails: tags must be about cleaning / homes / offices / small
   business and contain no off-topic word (animals, trash, dumps, nature, travel...); then Gemini LOOKS at every
   candidate next to the narration and rejects anything that doesn't clearly fit. If nothing fits, the bot draws a
   matching illustration by code (money, calendar, phone, checklist, team, reviews, growth, time, house) or a card -
   never a random clip. Never stops.
4. **Voice** - am_liam main; am_echo or af_heart when better suited.

## Secrets (Settings -> Secrets and variables -> Actions)
GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET (DFZ-Supercharged), DRIVE_REFRESH_TOKEN, YT_REFRESH_TOKEN (The Cleaning Boss
channel), GEMINI_API_KEY, PIXABAY_API_KEY.

## Buttons (Actions -> The Cleaning Boss daily video -> Run workflow)
test (preview, no upload) - check (test every login) - publish_now - normal - remake.
