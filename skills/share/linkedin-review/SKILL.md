---
name: linkedin-review
description: Tracks a published LinkedIn post in the second brain: records its metrics and comments, drafts replies in the user's voice, and turns results into lessons for the next post. Use when the user shares a post link, stats, an analytics screenshot or export, or comments to answer, or asks how a post performed or what to change next time.
---

# LinkedIn review: from published to lesson

The post's note in `Brain/work/projects/linkedin/posts/` holds everything; its sections and fields come from `POST-TEMPLATE.md` of the `linkedin-post` skill. The user publishes and posts every reply on LinkedIn themselves. When the user explicitly asks you to post one specific reply through the browser, show the exact text and post it only after they confirm that text.

## Steps

1. **Find the note** by link, date, or topic. For a post written elsewhere, create a note from the template with `status: published` and its text under «متن نهایی».
2. **Record the publish facts** on the first visit: `url`, `published` in the time zone of the readers, as the playbook names it, `weekday`, `format`, `length_chars`, `link_placement`, and `hook_type`. Set `status: published`.
3. **Take a snapshot** at about 24 hours and again at about 7 days, or whenever the user brings numbers. Use the first route available:
   - The user pastes numbers, sends a screenshot (read the image), or sends LinkedIn's analytics export (a spreadsheet).
   - When the user asks you to look, read their post's analytics and comments with the browser tool of your host and their own login, read-only.

   Append one row to «اعداد» with the measuring time, hours since publishing, every metric available, and where the numbers came from; copy the latest values into the frontmatter with `measured_at`. Set `status: measured`.
4. **Handle comments.** Copy each new comment into «کامنت‌ها» with the author's name as shown, and tag its type: question, disagreement, experience, praise, or spam. For each question, disagreement, and experience, draft a reply in the user's voice from the playbook that adds something new: a source, an example, or a follow-up question. Mark each reply's state as پیشنهادی, then منتشرشده once the user says it is posted. A comment that suggests a new post goes under «ایده‌های بعدی» in `Brain/work/projects/linkedin/LinkedIn.md`.
5. **Retro** after the 7-day snapshot, or when the user asks. Compute engagement rate as (reactions + comments + reposts) / impressions and compare this post with every earlier note at `measured` or `reviewed`: time, weekday, hook type, length, format, link placement, and topic. Fill «درس‌ها» with what worked, what did not, and one hypothesis to test in the next post. Until there are five measured posts, every finding is a hypothesis; say so. Add a row to «درس‌های تجربه‌شده» in `Brain/work/projects/linkedin/playbook.md` only for a pattern seen in at least two posts or a decision the user makes, with links to those posts. Set `status: reviewed`.

Report in the order `AGENTS.md` sets: what you did, what you found, what is still uncertain, and the next step, with the drafted replies ready to copy.
