# Writing a LinkedIn post

Reference for steps 5–7 of `linkedin-post`. Rules marked _hypothesis_ are common creator advice with no first-party source yet; the playbook's measured lessons override them.

## What the feed rewards (first-party)

- LinkedIn ranks with predicted actions per member: like, comment, share, and long dwell (time spent reading). Source: LinkedIn Engineering, "Understanding feed dwell time" (2020) and the LiRank paper (arXiv 2402.06859).
- The 2026 ranker reads what a post is actually about and matches it to each member's interests and career goals, favouring relevant, authentic professional content. Source: LinkedIn News, "Improving the Feed" (2026). So one clearly named topic per post serves both the reader and the ranker.

## Grounding

The reader is scrolling a feed, mid-task. Before writing, name what this reader already knows (the playbook's audience). Every term the post leans on is either known to that reader or explained in a sentence before it is used. This is Matt Pocock's _grounding_ rule from his writing skills: a line that leans on an unexplained idea loses the reader.

## Opening

The first two or three lines are all the reader sees before "…see more" (roughly 200 characters; _hypothesis_, since the cut varies by device). They decide the dwell. Candidate openings each take a different angle:

- **Scene**: the user's real moment, first person, with a time and a place ("امروز داشتم برای پروژه‌مان یک skill می‌نوشتم که…").
- **Turn**: a claim that flips what the reader assumes, which the body then earns.
- **Number**: one surprising figure from a first-hand source.

Each opening only promises what the body delivers.

## Body

- One thesis, carried by one leading word: a short phrase the post names once and returns to (for example, «ذهنیتِ بسته‌بندی‌شده»).
- Short paragraphs of one to three lines, with a blank line between them, so the post reads on a phone.
- The user's own experience carries the story; sources back the claims. Name sources in the text by person and venue («فلانی در فلان کنفرانس گفت…»), and put links in the first comment. Evidence (2025–2026, vendor studies, correlational): posts with a link in the body reach fewer people, with estimates from 3% (MagicPost, 287k posts, each creator against their own average) to 18.8% (Richard van der Blom, 1.3M posts) and higher; first-comment links show a smaller gap of about 10–15%. LinkedIn has not confirmed a penalty. Record `link_placement` so our own numbers decide.
- Every source the post links is named in the body with the one idea the post takes from it; a link the body never mentions leaves the reader asking why it is there.
- One concrete example beats three abstract points.
- Length: LinkedIn caps a post at 3,000 characters, links included. Persian text counts every half-space (ZWNJ), so count with a script before `ready`. The largest dataset (AuthoredUp, 372k posts, Sep 2025–Feb 2026) puts the best median engagement at 1,300–2,500 characters; a study comparing each writer against their own median (depost.ai, 13k posts) found length barely matters. Aim for 1,300–2,500 and record `length_chars`. A short post that leads to a site article (step 6 of the skill) is the exception: 5–10 lines.

## Ending

Close with one specific question the reader can answer from their own experience ("تیم شما اولین skill داخلی‌اش را برای چه کاری نوشت؟"). A short post with an article closes with its invitation instead. Zero to three hashtags (_hypothesis_).

## Persian posts

LinkedIn lays out each line by its first strong character. Start Persian lines with a Persian word so an English term at the start does not flip the line left-to-right. Keep English product terms in English, as `AGENTS.md` describes.

## Checklist before `ready`

1. The first two lines make sense alone and lean only on grounded ideas.
2. The post carries one thesis, and the leading word appears where the thesis turns.
3. Every number and quote matches a row in «منابع».
4. The user's own moment or opinion is in the post, in their voice from the playbook.
5. Read aloud: each sentence sounds like the user talking to a colleague, with concrete nouns and verbs in place of stock phrases such as «در دنیای امروز» or "game-changer".
6. The ending question is specific and answerable (in a short post with an article: the invitation is clear).
7. The post text, without the first comment, is under 3,000 characters by script count.
8. `length_chars`, `format`, `hook_type`, and `link_placement` are filled in the frontmatter.
