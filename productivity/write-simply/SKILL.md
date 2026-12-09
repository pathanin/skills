---
name: write-simply
description: Write and edit prose in ordinary words and simple sentences, so the ideas reach the reader and the words go unnoticed. Based on Paul Graham's essay "Write Simply". Use when drafting, editing, or reviewing a piece people read as writing (essays, articles, blog posts, docs, READMEs, reports, memos, proposals, emails, release notes, PR descriptions), or when asked to simplify, tighten, or edit a draft. Not for interface strings such as labels, hints, toasts, or button text.
---

# Write simply

Use ordinary words and simple sentences. The aim is what Paul Graham calls *saltintesta*, after
the dish saltimbocca ("leap into the mouth"): the ideas leap into the reader's head, and they
barely notice the words that got them there.

This covers writing that people read as a piece. Interface strings follow different logic and
aren't covered here. If the user has asked for a particular house style, its explicit rules win
where they conflict with this skill.

## Why

The reasons matter because they settle the close calls.

- **Attention is a budget.** Effort a reader spends on your prose is effort they don't spend on
  your ideas. Make the prose cheaper and they engage more deeply.
- **Readers quit partway.** Most readers run low on energy somewhere in the middle. The less
  friction there is, the more of them reach the end.
- **It's considerate.** Writing to impress makes readers do extra work so the writer can seem
  smart. Graham compares it to trailing a long train behind you that readers have to carry.
- **Many readers aren't native speakers.** Their grasp of the ideas can be well ahead of their
  grasp of the language. A hard topic doesn't license hard words.
- **It keeps you honest.** Fancy writing can hide ideas, and it can also hide having none. In
  Graham's words: "If you say nothing simply, it will be obvious to everyone, including you."
- **It lasts.** Future readers are in the same spot as foreign readers today, because the culture
  and the language will have changed. Lasting is a sign the job was done well, as it is with a
  well-made chair.

Graham's own main reason is more direct. A sentence that is too complicated, or a word that is
more intellectual than it needs to be, doesn't read as fancy to him. It reads as clumsy. Treat it
as a defect, not a style.

## What simple doesn't mean

- **Not shallow.** Keep the hard idea and the precise claim. Simplify the words that carry them.
- **Not clipped.** Simple means easy to follow on the first read. A run of short, punchy sentences
  is a style the reader notices, which defeats the goal. Join related ideas with "and", "but",
  "so", or "because".
- **Not stripped of voice.** Writing can't be pure ideas, and you might not want it to be. But as
  Graham puts it, the gap between most writing and pure ideas is not filled with poetry. Most of
  what stands between a draft and its ideas is clutter. Don't defend clutter as style.
- **Not a ban list.** A complicated sentence or a fancy word is fine for effect, but never by
  accident. The essay itself coins *saltintesta*, a fancy word used on purpose. It also uses
  images (a dish, a train, a chair) that are ordinary and make the point land faster. That's the
  test for any image or flourish: does it get the idea in faster, or is it decoration?

## Process: draft fast, then edit for a long time

Graham writes the first draft fast, then spends days editing, and much of the editing is cutting.
Copy that shape.

**Draft fast.** Get the ideas down in one go. Don't polish sentences yet. A lot of the draft will
be cut, and time spent polishing a sentence you later cut is wasted.

**Then edit in passes,** reading as the reader rather than as the writer. Expect editing to take
longer than drafting. Run the passes in this order, so you don't polish words in a paragraph
that a later pass would cut.

### 1. Say it plainly

For each paragraph, state its point in one plain sentence, the way you'd say it out loud to a
co-worker. One of three things happens:

- **The plain sentence says something.** Check that the paragraph delivers it. Often the plain
  sentence is clearer than the paragraph, and it should replace or lead it.
- **The plain sentence is empty or obvious.** The paragraph was hiding that. Find the real point
  (a fact, a mechanism, a number, an example) or cut the paragraph. Don't dress it up in better
  words.
- **You can't produce a plain sentence.** You don't know yet what you think. Work that out before
  you touch the wording.

> Our platform leverages cross-functional synergies to unlock actionable insights across the
> data lifecycle.

Said plainly, that's "We use our data to learn things", which says nothing. Either say what you
learn and how ("We match support tickets to usage logs, so we can see which features cause the
most tickets"), or cut it.

### 2. Cut

Most edits should be cuts, and cutting makes simple writing simpler. Cut whole sentences and
clauses before you trim single words. The usual candidates are throat-clearing openers,
restatements, a summary of the paragraph the reader just read, hedges that don't reflect a real
doubt, and lines that announce what's coming instead of saying it. If the piece reads as well
without a sentence, the sentence goes.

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
| methodology | method |
| functionality | feature |
| a large number of | many |
| make a decision | decide |

The tell is a word you picked because it sounds like writing, or sounds smart.

Technical terms are different. When a precise term is the word your readers actually use, it is
the ordinary word. Keep it, and define it in a few words where some readers won't know it. What
you drop is rarity, not precision. If the only exact word is a rare one, say the thing in common
words or define the rare word once.

Keep the non-native reader and the reader ten years from now in mind. Idioms, slang, in-jokes,
and references to this month's news don't travel across countries or years. Say the literal
thing.

### 4. Simple sentences

A sentence is too complicated when the reader has to read it twice, or hold something in mind
while waiting for the point. Common causes:

- The verb arrives late, after a pile of clauses, or far from its subject.
- Clauses nest inside clauses.
- Nouns stack up: "user account permission review process".
- Verbs get turned into nouns: "carry out an investigation of" instead of "investigate".
- Passive voice hides who did what, when that matters.

To fix one, find who does what and build the sentence around that subject and verb. If it carries
two ideas, split it.

> The implementation of the caching layer, which was undertaken in response to latency concerns
> raised by several enterprise customers during Q3, has resulted in a significant reduction in
> response times.

> In Q3, several enterprise customers told us the app was slow, so we added a cache. Responses
> are now much faster.

"Significant reduction" gave no number, so the rewrite doesn't invent one. If you have the number,
use it.

### 5. Read it as the reader

Read the whole piece once more, top to bottom, at normal reading speed. Mark each spot where your
attention landed on the words instead of the idea: a word you stopped on, a sentence you read
twice, a phrase that sounds like Writing. Each mark is one of two things:

- **On purpose.** You can name the effect it buys, such as a coined term the piece reuses, a long
  sentence whose length is the point, or the one exact word. Keep it.
- **An accident.** You can't name an effect. Fix it.

Give the second half the same care as the opening. Readers are most tired there, so that's where
friction makes them quit, and it's also where writers tend to stop editing.

## When the draft is yours

Your fluent default is the main risk. It produces sentences that sound like writing and carry
little, which is exactly what writing simply exposes. Run pass 1 hardest on your own paragraphs.
These patterns are almost always accidents:

- "It's not just X, it's Y", and other setups for a reveal.
- Groups of three by habit, when there are really two things, or four.
- Words that sound like writing: delve, tapestry, landscape, robust, seamless, pivotal, testament.
- A closing line that restates the paragraph or reaches for a moral.
- Bullet fragments where the ideas need to connect. If the bullets won't join into sentences that
  make an argument, the connections were missing, not just the punctuation.

## Editing someone else's writing

- The target is friction, not their voice. Keep their ideas, their claims, and any choice that is
  clearly on purpose. If you can't tell whether something is on purpose, leave it and ask.
- Don't fill an empty paragraph with content of your own. If pass 1 fails, say so and ask what
  they mean. Don't add facts, numbers, or examples they didn't give you.
- When asked to edit, return the edited text. When asked to review, list each change as the
  quoted passage, then the rewrite or "cut", then which pass it failed, in a few words. Leave out
  passages that already read simply.

## Other languages

The essay is about English, but the reasoning holds in any language: ordinary words are the words
your readers actually use.

In Thai technical writing, that often means keeping the English term (deploy, API, latency)
instead of a coined Thai term readers have to decode, such as ส่วนต่อประสานโปรแกรมประยุกต์ for API.
It also means everyday Thai over the formal official register. Filler verbs there do the same harm
as verbs turned into nouns in English: ทำการตรวจสอบ → ตรวจสอบ, ดำเนินการแก้ไข → แก้ไข,
มีความจำเป็นต้อง → ต้อง. Use the formal register only on purpose, for example in an official letter
that has to sound like one.

## Source

Paul Graham, "Write Simply", March 2021. https://paulgraham.com/simply.html
