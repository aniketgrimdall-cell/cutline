# Cutline

**Cut 5,597 words from *The Count of Monte Cristo*. What breaks 81 chapters later?**

**[Try the editing desk](https://aniketgrimdall-cell.github.io/cutline/)** · [Watch the 32-second demo](https://raw.githubusercontent.com/aniketgrimdall-cell/cutline/main/demo/cutline.mp4) · [Test retrieval](https://aniketgrimdall-cell.github.io/cutline/#test) · [Read an exported plan](demo/edit-plan.txt)

Dantès claims the power of vengeance at the end of chapter 30. In chapter 111 he realizes he has gone too far. Cutting the first scene weakens that reversal. Cutline gives editors both passages, a way to keep the setup and a working draft to revise.

[![Cutline maps chapter 30 to chapters 111 and 116 and shows the source passages side by side.](demo/desk.jpg)](https://aniketgrimdall-cell.github.io/cutline/)

### Try one edit

1. Open the desk on chapter 30. Click **Payoff** to [read paragraph 66 in context](demo/evidence.jpg). The book contains spoilers.
2. Choose **Keep setup passage**. The desk [retains 41 words](demo/rescue.jpg) and updates the cut to 5,556 words. One other link still needs review.
3. Choose **Export plan** to [download the plan or draft](demo/export.jpg). The draft retains 453,795 words. The other 116 chapters are untouched. Check the transitions before using it.
4. Open **Context test** and move the retrieval budget. With all of chapter 30 as its query, BM25 places that chapter 111 passage at rank 564, after reading 157,152 words including its block.

The [demo](https://aniketgrimdall-cell.github.io/cutline/) replays saved results in your browser. It needs no login or API key. For your own book, use the [desktop picker](#review-your-own-manuscript).

## How Savant is used

[SubQ Savant 1.4](https://docs.subq.ai/using-the-api/models/) is the continuity editor. [cutline.py](cutline.py) sends the **complete chapter text in order, in a single prompt**, through OpenCode or SubQ's Responses API. The only hints are the numbers of chapters being considered for removal. Every cut is a separate hypothetical within that prompt. No candidate scenes, keyword results, reference answers, summaries or embeddings go in.

Savant looks for dependencies, intervening retellings, changes of identity and emotional reversals. It proposes before/after quotations, what the reader loses, and an editorial repair. The deterministic part cannot generate a finding. It verifies the evidence Savant supplied, reconstructs a local reading desk, and computes how far a keyword search would need to read to expose each later passage.

A link must point forward. Each anchor must resolve to a single contiguous sequence of at least four words in **one paragraph of the claimed chapter**. Matching ignores case, punctuation and whitespace. The viewer displays the original wording and opens the full paragraph. Invalid and duplicate records are excluded and counted. A textual match does not certify the interpretation.

## Two full-book runs

Each row represents **one completed SubQ API request containing all 117 chapters and 459,351 words**. Both reviews considered chapters 4, 7, 18, 30, 33, 44, 47 and 77 as independent cuts. The first asked for up to four links per cut. The exploratory follow-up asked for up to three with a minimum gap of 32 chapters and explicitly sought hard-to-retrieve scenes.

| Saved response | Input tokens | Output tokens | Seconds | Passed checks | Payoffs within 20,000 BM25 words per cut |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Any distance](runs/savant.json) | 611,079 | 11,103 | 265.06 | 11 of 12 | 2 of 11 |
| [32+ chapters](runs/distance.json) | 611,451 | 18,017 | 204.80 | 8 of 16 | 1 of 8 |

Seven proposals failed quote matching and two fell short of the requested gap. The eight long-distance results span 32 to 104 chapters. No link survived for cuts 47 and 77 in that run. Switch to **Any distance** to review those chapters. The results are selective and the two prompts differ.

**A real error worth inspecting.** Open the other chapter 30 link, to chapter 116. Both quotes are genuine. Savant treats the old man as Morrel, but paragraph 78 identifies Dantès’s father. The desk preserves the model's proposal alongside a separate reading. [Codex annotations](data/readings.json) are keyed to the saved outputs and never fed into either request.

### Rebuild without inference

Open `web/index.html` directly after downloading the repository, or rebuild the [context test](demo/context.jpg) and a single-file edition with Python 3.10+.

```sh
python review.py --demo --out preview
python studio.py --folder preview --pack local-cutline.html
python -m unittest discover -s tests --buffer
```

The builder checks SHA-256 hashes of the manuscript, reconstructed prompt and model text in both receipts. Those hashes detect mismatches. They are local records, without a provider signature. Tests recompute the quote matches and BM25 ranks and compare the rebuilt edition to the published one. Fresh model answers can vary.

## Review your own manuscript

Python 3.10+ and the standard library suffice for the application. The desktop picker also uses Tk. Run these commands from the repository root.

```sh
python studio.py
```

Choose a UTF-8 Markdown or text file. Start each chapter with a line like `## The Lighthouse` and separate paragraphs with blank lines. Put the first heading on the first line. The picker counts words locally, lets you select multiple independent trials and requests confirmation before sending the full text. Start with a handful of chapters so the completion can cover each one. Your output folder contains the manuscript, a review receipt and a portable HTML desk.

- **OpenCode** requires [OpenCode v2](https://opencode.ai/) with `opencode/subq-savant-1.4-free` available. Set `OPENCODE_BIN` to the full path if the v2 CLI is not on PATH. Free availability and limits can change.
- **SubQ** requires `SUBQ_API_KEY` in the environment. The key stays out of the viewer and receipt. Review [pricing](https://docs.subq.ai/using-the-api/models/) before running.
- Only send material you have permission to share with your chosen provider. Provider retention applies. OpenCode may keep local sessions. Use a clean profile without unrelated integrations. Keep your output folder private. Notes and selected paragraphs persist in the viewer's local browser storage when available.

### Command line

Inspect the default book and prompt size offline.

```sh
python cutline.py
python -m unittest discover -s tests --buffer
```

To request a new review, choose a provider and explicitly add `--send`. The commands below send the public-domain sample once, then run locally. Use `--book path/to/book.md` on **both** commands for a different book, set valid chapter numbers and give the new review a fresh filename.

```sh
python cutline.py --provider subq --cuts 4 7 18 30 33 44 47 77 --count 3 --distance 32 --send --out local-run.json
python review.py --run local-run.json --out preview
python studio.py --pack local-desk.html --folder preview
```

This reproduces the long-distance request settings. For the original, use `--count 4 --distance 1`. SubQ defaults to streaming and low reasoning effort, as in both receipts. An earlier non-streaming attempt timed out without a usable response. The alternative provider flag is `--provider opencode`. The published runs used the direct API.

The runner will not silently switch models, split the book or overwrite a saved run. Long books may exceed provider or transport limits. The first command sends the manuscript and can incur charges. The second verifies the receipt and rebuilds the UI. The last embeds the book, application and artwork in a single file.

## The context test

A novel gives us no keywords for an unanticipated payoff. We give lexical retrieval **the entire candidate chapter** as the query, for free, and search only the remaining chapters. [review.py](review.py) partitions those chapters at paragraph boundaries after at least 220 whitespace-delimited words, allowing a shorter final block per chapter. BM25 uses `k1=1.2`, `b=0.75`, case-folded alphanumeric terms of three or more characters and query weights of `1 + ln(tf)`. Budget counts all words in ranked blocks up to and including the one holding the cited paragraph. Each candidate gets its own budget.

[Fourteen reference links](data/reference.json) were selected from the novel and [committed with the prompt before inference](https://github.com/aniketgrimdall-cell/cutline/commit/fd3b0c4a1efe94d430dc67db08a75df4c8a8cc80). At a budget of 20,000 retrieved words per cut, 7 of 14 reference payoffs fit. For instance, rank 424 is the scene in which Andrea addresses his adoptive father, tied to an account of reclaiming a child 63 chapters earlier.

The [original review](https://aniketgrimdall-cell.github.io/cutline/?review=original#test) shares 6 of the 14 reference chapter pairs and 0 of the exact paragraph pairs. This small reading list is specific to one book. Other useful links can exist between different paragraphs.

The experiment measures which passages a search exposes. It cannot tell us how well a second model would answer or establish that all retrieval methods would miss the link. A targeted query, embeddings or iterative search can do better. A cut with no matched evidence should never be assumed safe.

## Sources and credits

- Alexandre Dumas, *The Count of Monte Cristo*, translated by Chapman and Hall. [Standard Ebooks edition](https://standardebooks.org/ebooks/alexandre-dumas/the-count-of-monte-cristo/chapman-and-hall), [pinned source](https://github.com/standardebooks/alexandre-dumas_the-count-of-monte-cristo_chapman-and-hall/tree/983d003135bd3588dda6abea03a658a0270e69d2). The text is public domain in the US. Standard Ebooks dedicates its contributions under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Check local rights before redistribution.
- `python scripts/source.py` downloads that revision and regenerates the normalized chapter text. It omits front and back matter, flattens inline formatting, removes discretionary spacing marks and preserves letters and table text as blocks. Word totals exclude headings and use whitespace splitting.
- Original application developed with OpenAI Codex. The harbour illustration was generated with OpenAI image generation for this project. No third-party runtime libraries or hosted fonts are bundled. The source code is available for inspection. The book retains its own rights status.
