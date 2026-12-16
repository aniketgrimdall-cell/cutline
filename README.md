# Cutline

**What breaks if you cut a chapter?** Cutline helps an editor making an abridgment trace the later scenes that depend on a passage. Keep a paragraph, restore the chapter or annotate the rewrite. Export the plan and a working copy of the book.

The example is *The Count of Monte Cristo* by Alexandre Dumas, translated by Chapman and Hall. Its 117 chapters contain 459,351 words in this edition. A silk purse changes hands, becomes a family relic and eventually identifies a benefactor. An editor needs the later scenes to decide how much of the first one can go.

## How Savant is used

[SubQ Savant 1.4](https://docs.subq.ai/using-the-api/models/) is the continuity editor. [cutline.py](cutline.py) sends the **complete chapter text in order, in a single prompt**, through OpenCode or SubQ's Responses API. The only hints are the numbers of chapters being considered for removal. Every cut is a separate hypothetical within that prompt. No candidate scenes, keyword results, reference answers, summaries or embeddings go in.

Savant looks for dependencies, intervening retellings, changes of identity and emotional reversals. It proposes before/after quotations, what the reader loses, and an editorial repair. The deterministic part cannot generate a finding. It verifies the evidence Savant supplied, reconstructs a local reading desk, and computes how far a keyword search would need to read to expose each later passage.

A link must point forward. Each anchor must resolve to a single contiguous sequence of at least four words in **one paragraph of the claimed chapter**. Matching ignores case, punctuation and whitespace. The viewer displays the original wording and opens the full paragraph. Invalid and duplicate records are excluded and counted. A textual match does not certify the interpretation.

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
python cutline.py --provider opencode --cuts 4 7 18 30 33 44 47 77 --send --out local-run.json
python review.py --run local-run.json --out preview
python studio.py --pack local-desk.html --folder preview
```

The runner will not silently switch models, split the book or overwrite a saved run. Long books may exceed provider or transport limits. The first command sends the manuscript and can incur charges. The second verifies the receipt and rebuilds the UI. The last embeds the book, application and artwork in a single file.

## The context test

A novel gives us no keywords for an unanticipated payoff. We give lexical retrieval **the entire candidate chapter** as the query, for free, and search only the remaining chapters. [review.py](review.py) partitions those chapters at paragraph boundaries after at least 220 whitespace-delimited words, allowing a shorter final block per chapter. BM25 uses `k1=1.2`, `b=0.75`, case-folded alphanumeric terms of three or more characters and query weights of `1 + ln(tf)`. Budget counts all words in ranked blocks up to and including the one holding the cited paragraph. Each candidate gets its own budget.

[Fourteen reference links](data/reference.json) were selected from the novel and [committed with the prompt before inference](https://github.com/aniketgrimdall-cell/cutline/commit/fd3b0c4a1efe94d430dc67db08a75df4c8a8cc80). At a budget of 20,000 retrieved words per cut, 7 of 14 reference payoffs fit. For instance, rank 424 is the scene in which Andrea addresses his adoptive father, tied to an account of reclaiming a child 63 chapters earlier.

This is a passage-availability experiment. It does not measure a second model’s answer quality. The reference is small, selective and specific to this book. A targeted query, embeddings or iterative search can do better. The desk distinguishes reference coverage, chapter-pair overlap, exact paragraph overlap and the visibility of Savant’s own citations. Missing links are possible. A cut with no matched evidence should never be assumed safe.

## Sources and credits

- Alexandre Dumas, *The Count of Monte Cristo*, translated by Chapman and Hall. [Standard Ebooks edition](https://standardebooks.org/ebooks/alexandre-dumas/the-count-of-monte-cristo/chapman-and-hall), [pinned source](https://github.com/standardebooks/alexandre-dumas_the-count-of-monte-cristo_chapman-and-hall/tree/983d003135bd3588dda6abea03a658a0270e69d2). The text is public domain in the US. Standard Ebooks dedicates its contributions under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Check local rights before redistribution.
- `python scripts/source.py` downloads that revision and regenerates the normalized chapter text. It omits front and back matter, flattens inline formatting, removes discretionary spacing marks and preserves letters and table text as blocks. Word totals exclude headings and use whitespace splitting.
- Original application developed with OpenAI Codex. The harbour illustration was generated with OpenAI image generation for this project. No third-party runtime libraries or hosted fonts are bundled. The source code is available for inspection. The book retains its own rights status.
