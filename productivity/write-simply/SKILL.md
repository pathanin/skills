---
name: write-simply
description: Write and edit prose in ordinary words and simple sentences, so the ideas reach the reader and the words go unnoticed. Based on Paul Graham's essay "Write Simply". Use when drafting, editing, or reviewing prose people read through, such as essays, articles, blog posts, docs, READMEs, reports, memos, proposals, emails, release notes, and PR descriptions, or when asked to simplify, tighten, or edit a draft. Not for interface strings such as labels, hints, toasts, or button text.
---

# Write simply

Use ordinary words and simple sentences. The aim is what Paul Graham calls *saltintesta*, after
the dish saltimbocca ("leap into the mouth"): the ideas leap into the reader's head, and they
barely notice the words that got them there.

For most writing, most of the time, aim for pure ideas. You can't get all the way there, and you
might not want to. But as Graham puts it, the gap between most writing and pure ideas is not
filled with poetry. Most of it is clutter, so don't defend clutter as style.

This covers prose people read through, such as essays, docs, reports, emails, READMEs, and PR
descriptions. It doesn't cover interface strings. The user's own instructions for the piece
(house style, format, length) win where they conflict with this skill.

## Why

These advantages are real, and they help with borderline cases:

- **Attention is a budget.** Effort a reader spends on your prose is effort they don't spend on
  your ideas. Make the prose cheaper and they engage more deeply.
- **Readers quit partway.** Most readers run low on energy somewhere in the middle. The less
  friction there is, the more of them reach the end.
- **It's considerate.** Writing to impress makes readers do extra work so the writer can seem
  cool. Graham compares it to trailing a long train behind you that readers have to carry.
- **If you write in English, many readers aren't native speakers.** Their grasp of the ideas can
  be well ahead of their grasp of the language. A hard topic doesn't mean you can use hard words.
- **It keeps you honest.** Fancy writing can hide ideas, and it can also hide having none. In
  Graham's words: "If you say nothing simply, it will be obvious to everyone, including you."
- **It lasts.** Future readers are in the same spot as foreign readers today, because the culture
  and the language will have changed. Lasting is a sign the job was done well, as it is with a
  well-made chair.

But Graham says none of these is why he writes simply. He does it because it offends him not to.
A sentence that seems too complicated, or a word more intellectual than it needs to be, doesn't
seem fancy to him. It seems clumsy. Build the same reflex: treat a complicated sentence as a
defect, not a style.

## What simple doesn't mean

- **Not shallow.** Keep the hard idea and the precise claim. Simplify the words that carry them.
- **Not clipped.** Simple means easy to follow on the first read. A run of short, punchy sentences
  is a style the reader notices, which defeats the goal. Join related ideas with "and", "but",
  "so", or "because".
- **Not a ban list.** A complicated sentence or a fancy word is fine for effect, but never by
  accident. The essay itself coins *saltintesta*, a fancy word used on purpose, and it makes its
  points with ordinary images (a dish, a train, a chair). The test for any image or flourish is
  whether you can name the effect it buys. If you can't, it's decoration.

## Process: draft fast, then edit for a long time

Graham writes the first draft fast, then spends days editing, trying to get everything just
right. Much of that editing is cutting. Copy that shape.

**Draft fast.** Get the ideas down in one go. Don't polish sentences yet. A lot of the draft will
be cut, and polishing a sentence you later cut is wasted work. If a fact the reader needs is
missing (a date, a name, a number), put in a visible placeholder like `[date]` and keep going.
Don't write around the gap.

**Then edit in passes,** reading as the reader rather than as the writer. Expect editing to take
longer than drafting. Run the passes in this order, so you don't polish words in a paragraph that
a later pass would cut. For a short piece, such as a three-line email, run them all in one read.

### 1. Say it plainly

For each paragraph, state its point in one plain sentence, the way you'd say it out loud to a
co-worker. Do the same for any single sentence that makes a big claim. One of three things
happens:

- **The plain sentence says something.** Check that the paragraph delivers it. Often the plain
  sentence is clearer than the paragraph, and it should replace or lead it.
- **The plain sentence is empty or obvious.** The paragraph was hiding that. Replace it with the
  real point if you have one (a fact, a mechanism, a number, an example), or cut it. Don't just
  reword it, and don't make up a point to fill the space.
- **You can't produce a plain sentence.** You don't know yet what you think. Work that out before
  you touch the wording.

> Our platform leverages cross-functional synergies to unlock actionable insights across the
> data lifecycle.

Said plainly, that's "We use our data to learn things", which says nothing. Either say what you
learn and how ("We match support tickets to usage logs, so we can see which features cause the
most tickets"), or cut it.

Intensifiers fail this pass more quietly. Words like *comprehensive*, *lightning-fast*,
*seamless*, and *significant* are claims with the evidence left out. Put the evidence in (what
was compared, the benchmark, the number), or drop the word.

### 2. Cut

Expect much of the editing to be cutting, which makes simple writing simpler. Cut whole sentences
and clauses before you trim single words. The usual candidates are openers that warm up before
the point, restatements, a summary of the paragraph the reader just read, hedges that don't
reflect a real doubt, and lines that announce what's coming instead of saying it.

Cut what carries no idea, not every step a reader could work out alone. If someone reading in
their second language would have to stop and infer a consequence, say it.

If the user asked for a length and the cut piece comes in short, don't pad it back up. Say which
missing facts would justify more words.

### 3. Ordinary words

For each word that isn't everyday, ask whether a more ordinary word says the same thing. If one
does, swap it.

| Instead of | Write |
|---|---|
| utilize, leverage | use |
| facilitate | help, let |
| commence | start |
| prior to | before |
| in order to | to |
| approximately | about |
| a large number of | many |
| make a decision | decide |

The sign is a word you picked because it sounds like writing, or sounds smart.

Technical terms are different. When a precise term is the word your readers actually use, it is
the ordinary word. Keep it, and define it in a few words where some readers won't know it. If the
only exact word is a rare one, define it once, or say the thing in common words.

If you don't know who will read the piece, assume smart readers who don't share your jargon, some
of them reading in a second language. Those readers, and readers ten years from now, struggle
with:

- Idioms, slang, in-jokes, and references to this month's news.
- Phrasal verbs (end up, reach out, roll out) where a single plain verb exists.
- Words with a second common meaning that also fits the sentence, like the "outgoing" on-call
  person.

Say the literal thing, or use an image whose meaning is in its own words, like a chair built to
last.

### 4. Simple sentences

A sentence is too complicated when the reader has to read it twice, or hold something in mind
while waiting for the point. Common causes:

- The verb arrives late, after a pile of clauses, or far from its subject.
- Clauses nest inside clauses.
- Nouns stack up: "user account permission review process".
- Verbs get turned into nouns: "carry out an investigation of" instead of "investigate".
- Passive voice hides who did what, when that matters.

To fix one, find who does what and build the sentence around that subject and verb. If it carries
two ideas the reader has to untangle, split it, or join them with "and", "but", or "so" so the
link is plain.

> The implementation of the caching layer, which was undertaken in response to latency concerns
> raised by several enterprise customers during Q3, has resulted in a significant reduction in
> response times.

> In Q3, several enterprise customers told us responses were slow, so we added a cache.
> Responses are now much faster.

"Significant reduction" gave no number, so the rewrite doesn't invent one. If you have the number,
use it.

### 5. Read it as the reader

Read the whole piece once more, top to bottom, at normal reading speed. Mark each spot where your
attention landed on the words instead of the idea: a word you stopped on, a sentence you read
twice, a phrase that sounds like writing for its own sake. Each mark is one of two things:

- **On purpose.** You can name the effect it buys, such as a coined term the piece reuses, a long
  sentence whose length is the point, or the one exact word. Keep it.
- **An accident.** You can't name an effect. Fix it.

Give the second half the same care as the opening. Readers are most tired there, so that's where
friction makes them quit, and it's also where writers tend to stop editing.

Graham's days of editing let him come back to a draft as a stranger would. Rereading your own
draft right away doesn't do that. For a long piece that matters, if you can start a subagent,
give it only the text and ask where it stopped or read twice.

## Patterns that are almost always accidents

These show up in anyone's draft, and most of all in yours. Your main risk is your default way of
writing: fluent sentences that sound like writing and carry little, which is exactly what writing
simply exposes. Run pass 1 hardest on your own paragraphs.

- "It's not just X, it's Y", and other setups for a reveal.
- Groups of three by habit, when there are really two things, or four.
- Words that sound like writing: delve, tapestry, seamless, pivotal, testament, and robust or
  landscape outside their literal or technical senses.
- A closing line that restates the paragraph or reaches for a moral.
- Bullet fragments where the ideas need to connect. If the bullets won't join into sentences that
  make an argument, the ideas weren't connected yet.
- In your own draft, claims nobody gave you, such as a benefit you assumed or a promise like
  "nothing else is changing". Cut them, or turn them into questions for the user.

## Editing someone else's writing

- The target is friction, not their voice. Voice is what's particular to the writer: their
  stance, their humor, their own plain words. Stock phrases and hype aren't voice, because they
  read the same in everyone's writing. Keep their ideas, their claims, and any choice that is
  clearly on purpose. If you can't tell, leave it and ask.
- Don't add facts, numbers, or examples they didn't give you. If pass 1 finds a paragraph empty,
  say so and ask what they mean. If a claim has no evidence, keep the claim and ask for the
  evidence.
- When asked to edit, return the edited text, plus a short note on anything you guessed at or
  need them to answer.
- When asked to review, give one entry per change: the quoted passage, then what to do (a rewrite,
  "cut", "move", or a question when you can't tell what they meant), then which pass it failed, in
  a few words. Skip passages that already read simply, unless the fix is to build around one of
  them.

## Other languages

Only one of the essay's points, the one about non-native readers, is specific to English. The rest
holds in any language: ordinary words are the words your readers actually use.

In Thai technical writing, that often means keeping the English term (deploy, API, latency)
instead of a coined Thai term readers have to decode, such as ส่วนต่อประสานโปรแกรมประยุกต์ for API.
It also means plain written Thai: not the official register (ภาษาราชการ), and not spoken Thai
either. Filler such as ทำการ, ดำเนินการ, and มีความ does what verbs turned into nouns do in
English: ทำการตรวจสอบ → ตรวจสอบ, ดำเนินการแก้ไข → แก้ไข, มีความจำเป็นต้อง → จำเป็นต้อง. Use the
official register only on purpose, for example in an official letter that has to sound like one.

## Source

Paul Graham, "Write Simply", March 2021. https://paulgraham.com/simply.html
