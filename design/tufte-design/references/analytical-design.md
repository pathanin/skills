# Analytical Design, Sparklines, and Layering

Extends `tufte-principles.md` with material from *Envisioning Information* (1990), *Visual Explanations* (1997), and *Beautiful Evidence* (2006). The range-frame and dot-dash plot in section 6 come from the first book, *The Visual Display of Quantitative Information* (1983), chapter 6.

---

## 1. The Six Principles of Analytical Design

From *Beautiful Evidence*. The most actionable framework Tufte produced — applies to any analytical presentation, not just charts.

1. **Comparison first**
   The fundamental analytical act. Every display should answer "compared to what?"

2. **Reveal mechanism, not just outcome**
   Move beyond description to causality, structure, explanation. What's the *why* behind the pattern?

3. **Embrace multivariate data**
   Real problems involve more than one or two variables. Single-variable views hide interactions.

4. **Interleave words, numbers, and images**
   Don't segregate by mode. Labels next to the data they describe; equations next to the curves they generate.

5. **Document the evidence**
   Provenance, authorship, scales, sources, measurements. Trust requires traceability.

6. **Content quality decides everything**
   No amount of design fixes weak evidence. Relevance and integrity of content matter more than every other principle combined.

**Use in critique:** walk through all six. The lowest-scoring principle is usually the biggest improvement opportunity.

---

## 2. Sparklines

*Beautiful Evidence*, "Sparklines: Intense, Simple, Word-Sized Graphics." Tufte defines a sparkline as a small, intense, simple, word-sized graphic with typographic resolution: it can go anywhere a word or number can.

**Defining properties:**
- Typographic resolution — sized like a word, embedded in prose, tables, and lists
- No frames, axes, or gridlines; context comes from the surrounding words and numbers
- Reveals shape, trend, variability at a glance; approximately right rather than exactly wrong

**Design rules (from Tufte's book and his sparkline notes):**
- Size it like a word: in his table example a sparkline runs about 14 letterspaces. Its height is the line of text it sits in.
- Add context as a gray band showing the normal range, so readings above or below normal show at a glance without an axis.
- Mark only a few points with modest color, such as the first and last values, or the low and high. Keep highlight color restrained; sparklines must not become stoplight charts.
- Pair with the numbers that matter, usually the latest value: `120 ▁▂▃▅▇▇▆▅ 132`
- Make it lumpy: choose the aspect ratio so the line is neither spiky nor flat. Graphics should be somewhat longer than tall, and the aspect ratio partly data-driven.
- Stack sparklines in tables so the eye compares rows vertically; many sparklines on one page sit side by side in space rather than spread across screens.

**When to use:**
- Dashboards with many metrics (one row per metric: name | sparkline | current | delta)
- Inline prose: "revenue trended up ▁▂▄▆▇ over the quarter"
- Anywhere a full chart would dominate but trend matters

**When not to use:**
- When precise readings matter — sparklines show shape, not value
- For categorical or part-to-whole data

---

## 3. Layering and Separation

From *Envisioning Information*. The most useful concept for dense displays.

**The principle:** Visually distinct elements can coexist in the same space if they're *layered* — separated by value, weight, hue, or transparency rather than spatial isolation.

**Techniques:**
- **1+1=3 effect:** two heavy lines next to each other create a phantom third line. Lighten one to suppress this.
- **Hierarchy by weight:** primary data in dark/saturated; secondary in light gray; annotations even lighter.
- **Color for separation, not decoration:** distinct hues let overlapping data remain readable.
- **Whisper, don't shout:** grids, axes, reference lines should fade into the background — present but unobtrusive.

**Test:** squint at the graphic. The most important data should remain visible; chartjunk should disappear first.

---

## 4. Micro/Macro Design

Distinct from raw data density. A micro/macro graphic reveals **different stories at different viewing distances**.

- **Macro view** (zoomed out, peripheral): overall pattern, shape, trend
- **Micro view** (close inspection): individual data points, labels, exceptions

**Canonical examples:**
- Vietnam Memorial: macro = sweep of names; micro = a single name
- Galaxy maps: macro = structure; micro = individual stars
- Financial tables with sparklines: macro = which rows trended up; micro = the actual values

**Design implication:** don't choose between overview and detail — show both simultaneously by layering.

---

## 5. Escaping Flatland

The 2D page/screen is inherently flat; good information design adds dimensions *without* 3D gimmicks.

**Dimensions you can add on flat media:**
- Color (categorical or sequential)
- Size (continuous)
- Shape (categorical)
- Position (2-3 axes via projection)
- Time (small multiples, animation, or sparkline-style inline series)
- Layering (foreground/background via value)

**Anti-pattern:** 3D bar charts, pie charts with depth, isometric projections that distort proportions. These add visual dimension without adding information dimension — pure chartjunk.

---

## 6. Range-Frame and Dot-Dash Plot

Tufte's signature reinventions of standard chart elements. Direct applications of data-ink maximization.

**Range-frame:**
- Replace the full axis with a line that spans only the *range of actual data*
- Axis ends at min/max values, not arbitrary round numbers
- Tells the viewer the data extent without explicit annotation

**Dot-dash plot:**
- Scatter plot where the axes are replaced by marginal rug plots
- Each axis becomes a 1D distribution of the data on that variable
- Same ink, more information — the axes now show marginal density

**Pattern:** every standard chart element (axis, tick, gridline) can be redesigned to carry data.

---

## 7. Confections, Parallelism, Narrative

From *Visual Explanations*.

**Confections** (*Visual Explanations*, chapter 7): an assembly of many visual events, selected from different streams of story and juxtaposed on one flat surface. Confections illustrate an argument, present and enforce visual comparisons, and combine the real with the imagined. Tufte's examples include allegorical title pages, Pugin's comparative plate of old and new architecture, and illustrated visual lists and catalogues. They work when every element serves the argument.

**Parallelism:** repetition of visual structure to enable comparison — small multiples are one form, but parallelism extends to side-by-side maps, before/after states, repeated annotation styles.

**Narrative graphics of space and time** (*Envisioning Information*, chapter 6; Minard first appears in *The Visual Display of Quantitative Information*): combine spatial and temporal dimensions in one frame. Minard's map of Napoleon's 1812 campaign encodes army size, geography, direction of movement, temperature, and time at once. It is a narrative graphic, not a confection.

---

## 8. Cause and Effect

From *Visual Explanations*, chapter 2, "Visual and Statistical Thinking: Displays of Evidence for Making Decisions," which sets John Snow's 1854 cholera map beside the Challenger launch decision. Causality is hard to visualize because it requires showing both the variables and the mechanism linking them.

**Techniques:**
- Show the intervention and the response in the same frame
- Annotate the causal mechanism directly on the data
- Use sequence (small multiples through time) to imply mechanism
- Pair the data display with a process diagram showing the proposed cause

**Worked example:** Challenger O-ring decision. The available data, plotted against temperature, showed catastrophic risk — but the engineers presented it in a way that hid the causal relationship. Tufte's redesign makes the causality unavoidable.

---

## 9. Links and Causal Arrows

From *Beautiful Evidence*, "Links and Causal Arrows: Ambiguity in Action." Lines and arrows in diagrams (flowcharts, architecture sketches, org charts, causal models) are often the vaguest marks on the page: one generic arrow stands for "causes," "calls," "precedes," "contains," and "is related to."

**Guidance:**
- A link should say something specific: what flows or acts along it, when and how it operates, its strength and persistence, and how credible the evidence for it is.
- Use identical links only where identical processes operate. If two arrows mean different things, make them look different and label what each means.
- Label links directly on the line where the meaning isn't obvious, rather than in a distant legend.
- Treat the links as evidence too: an arrow asserts a relationship, and an unsupported arrow is an unsupported claim.

---

## 10. Mapped Pictures

From *Beautiful Evidence*, "Mapped Pictures: Images as Evidence and Explanation." Galileo's drawings of Jupiter's moons became quantitative evidence because they carried observation times, labels, and distances in a stated unit.

**Guidance for screenshots, photos, renders, and diagrams of physical things:**
- Add a scale, labels on the parts that matter, and the time or condition of capture.
- Annotate directly on the image with leader lines rather than with a numbered key elsewhere.
- An image without scale or annotation reads as decoration or advertising; the same image with them reads as evidence.

---

## 11. Corruption in Evidence Presentations

From *Beautiful Evidence*, "Corruption in Evidence Presentations: Effects Without Causes, Cherry Picking, Overreaching, Chartjunk, and the Rage to Conclude." The checks a reader or reviewer should run on any presentation of evidence:

- **Effects without causes:** outcomes stated with no agent or mechanism. Passive voice and bullet outlines make this easy ("revenue will be accelerated"). Say who will do what, how, when, and where.
- **Cherry-picking:** a time window, subset, or baseline chosen to make the point. Ask what the full range shows and how the evidence was selected.
- **Overreaching:** a conclusion that goes beyond what the data can support, such as a general claim from a narrow sample.
- **Chartjunk:** decoration that distracts from or distorts the evidence.
- **The rage to conclude:** seeing patterns in noise.

Tufte also warns against premature skepticism: many presentations are not corrupt, so raise these as questions to check, not accusations.

**Two later checks** (from Tufte's 2013 notes on statistical graphics, not the book):
- **Random comparison:** set the observed display beside versions regenerated from random data. If they look alike, the pattern isn't established.
- **Documentation box:** give each statistical display a short record of the data source, where the data lives, who did the analysis, and whether the analysis was specified in advance. It makes cherry-picking harder to hide.

---

## Quick Reference: Extended Tufte Test

After applying the standard 7-question test in `tufte-principles.md`, add:

8. **Comparison:** Does the graphic answer "compared to what?"
9. **Causality:** Is the mechanism or explanation visible, not just the pattern?
10. **Multivariate:** Are interactions among variables shown, or has the problem been over-reduced?
11. **Integration:** Are words, numbers, and images interleaved — or segregated?
12. **Documentation:** Can a stranger evaluate the evidence (sources, scales, authorship)?
13. **Layering:** Do important elements dominate; do secondary elements recede?
14. **Micro/macro:** Does the display reward both a glance and a close read?
15. **Links:** Does every line or arrow in a diagram say what it means, with different meanings drawn differently?
16. **Images:** Do pictures used as evidence carry a scale, labels, and the time of capture?
17. **Corruption:** Could the window, subset, or baseline have been chosen to make the point? Is any effect stated without a cause?
