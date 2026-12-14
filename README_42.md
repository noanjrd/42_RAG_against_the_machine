*This project has been created as part of the 42 curriculum by njard.*

# RAG against the machine

## Description

A Retrieval-Augmented Generation (RAG) system that answers questions about the [vLLM 0.10.1](https://github.com/vllm-project/vllm) repository, entirely locally and from the command line.

**Goal:** given a question, retrieve the few snippets (file path and character range) of the codebase that answer it, then let a small local model (`Qwen/Qwen3-0.6B`) write an answer grounded in those snippets. Retrieval quality is measured with recall@k.

**Overview:** the pipeline has four stages:

1. **Indexing:** chunk the corpus and turn each chunk into normalized words.
2. **Retrieving:** rank the chunks against the question with BM25.
3. **Augmenting:** put the best passages and the question in a prompt.
4. **Generating:** Qwen3-0.6B writes the answer from those passages.

Everything is exposed through a Python Fire CLI, with tqdm progress bars on long operations and pydantic models for the data exchanged between stages. Retrieval is purely lexical, so `index`, `search` and `search_dataset` never load the LLM.

## Instructions

Requirements: Python 3.13+, [uv](https://docs.astral.sh/uv/), about 2.5 GB of free RAM, and network access once to download the Qwen3-0.6B weights (about 1.2 GB, cached afterwards; only `answer` and `answer_dataset` need them).

The `data/` folder is git-ignored. The corpus and the datasets are shipped as zip archives in `compressed/` and must be extracted first:

```bash
make install                                   # uv sync

mkdir -p data/raw
unzip compressed/vllm-0.10.1.zip -d data/raw   # gives data/raw/vllm-0.10.1/
unzip compressed/datasets.zip -d data          # gives data/datasets/{Answered,Unanswered}Questions/
```

Then run the pipeline (every command has the form `uv run python -m src <command> [options]`):

```bash
uv run python -m src index --max_chunk_size 2000
uv run python -m src search "How to configure the OpenAI server?" --k 5
uv run python -m src search_dataset \
    --dataset_path data/datasets/UnansweredQuestions/dataset_docs_public.json \
    --k 10 --save_directory data/output/search_results/UnansweredQuestions
uv run python -m src answer "How do I enable prefix caching?" --k 5
uv run python -m src answer_dataset \
    --student_search_results_path data/output/search_results/UnansweredQuestions/dataset_docs_public.json \
    --save_directory data/output/search_results_and_answer/UnansweredQuestions
uv run python -m src evaluate \
    --student_search_results_path data/output/search_results/UnansweredQuestions/dataset_docs_public.json \
    --dataset_path data/datasets/AnsweredQuestions/dataset_docs_public.json
```

Pass `--k` after the command name: Fire then hands the flag to the command.

Makefile rules: `install`, `run`, `debug`, `clean`, `lint` (flake8 and mypy with the flags required by the subject), plus shortcuts for each command (`make index`, `make search_dataset_docs`, `make evaluate_code`, ...).

## System architecture

```
 data/raw/ ──► Chunking ──► Word processing ──► data/processed/index.json
                                                        │
 question ──► word processing (same pipeline) ──► BM25 top-k ──► sources (file, first, last)
                                                        │
                       read the ranges from the original files, merge touching ones
                                                        │
                              prompt + Qwen3-0.6B ──► answer (JSON)
```

| Component | Folder | Role |
|---|---|---|
| Indexer | `src/index/` | Chunks files (code and text strategies), turns chunks into words, writes the index |
| Searcher | `src/search/` | BM25 scoring; handles one query or a whole dataset in one pass |
| Answerer | `src/answer/` | Rebuilds passages from the original files, builds the prompt |
| LLM wrapper | `src/llm/` | Loads the Qwen3 tokenizer and model, generates the answer |
| Models | `src/models/` | Pydantic models (`MinimalSource`, `UnansweredQuestion`, `AnsweredQuestion`, `RagDataset`, `MinimalSearchResults`, `MinimalAnswer`, `StudentSearchResults`, `StudentSearchResultsAndAnswer`) |
| Evaluation | `src/evaluation/` | Own recall@k computation (IoU >= 0.05) |
| Helpers | `src/utils.py` | Stopwords, stemming, identifier extraction, merging of touching sources |
| CLI | `src/__main__.py` | Fire entry point |

The same word processing is applied to chunks and queries, so their words match.

## Chunking strategy

Only `.py`, `.md` and `.txt` files are indexed. Every chunk stores its file path, its `first_char_index` / `last_char_index` in the original file and whether it is code. No chunk exceeds `--max_chunk_size` (default 2000 characters).

- **Python files:** parsed with `ast`; each function is one chunk. A function longer than the limit is cut into fixed-size pieces. The code between functions (imports, constants, class headers) is also indexed, in fixed-size pieces.
- **Markdown files:** split recursively on separators from coarse to fine (`\n# `, `\n## `, `\n### `, `\n\n`, `\n`). A piece that is still too long after the last separator is cut into fixed-size pieces. Consecutive small pieces are then merged back together as long as they stay under the limit, otherwise many chunks were only a line long.
- **Text files:** same recursive strategy, with only `\n\n` and `\n`.

Character offsets always refer to the original file, so any source can be recovered with `text[first:last]`.

## Retrieval method

- **Word processing:** lowercase, keep runs of `[a-z0-9_]`, remove English stopwords, replace a few accented letters, and strip a simple suffix (`s`, `ed`, `ing`) so that `requests` matches `request`. The words of the file path (`docs`, `serving`, ...) are added to every chunk. For code chunks the full identifiers (`max_model_len`) and their parts (`max`, `model`, `len`) are both kept, so a question can match either a paraphrase or a verbatim identifier.
- **Ranking:** BM25 implemented from scratch with `k1 = 1.2` and `b = 0.5`. The index is scanned once and the top-k chunks of every question are kept at the same time, so a whole dataset is scored in a single pass.
- Exactly `k` sources are always returned, ordered by score.

## Performance analysis

Measured with `index --max_chunk_size 2000`, `search_dataset --k 10` and the built-in `evaluate` command (same rule as the moulinette: same file and IoU >= 0.05):

| Dataset | Questions | Recall@1 | Recall@3 | Recall@5 | Recall@10 | Required @5 |
|---|---|---|---|---|---|---|
| Documentation | 100 | 56% | 74% | **82%** | 83% | 80% |
| Code | 99 | 40% | 47% | **56%** | 66% | 50% |

| Step | Time | Limit |
|---|---|---|
| Indexing (1968 files, 40246 chunks) | ~20 s | 5 min |
| `search_dataset`, 100 questions (including start-up and index loading) | ~20 s | 90 s for 200 questions |

Both recall thresholds are met. Documentation questions are easier because they usually share vocabulary with the Markdown pages; code questions often paraphrase what a function does, which lexical search matches less well. These scores come from the public questions the pipeline was tuned on, so a hidden set may score slightly lower.

**Chunk size:** smaller `--max_chunk_size` values give more precise chunks, but split one answer across several chunks and give BM25 less context per chunk. 2000 (the maximum allowed by the moulinette) gave the best recall, and is the default.

## Design decisions

- **BM25 over TF-IDF:** term-frequency saturation and length normalization suit chunks of very different sizes. `k1` and `b` were tuned empirically on the public datasets.
- **Words instead of the LLM tokenizer:** the first version used the Qwen3 tokenizer, which cuts words into sub-word pieces (`quant` + `ization`) that match everywhere in the corpus. Whole words gave the biggest single gain in recall.
- **One chunk per function:** a function is the natural unit a code question is about, and it keeps its name and parameters together.
- **Index stored as JSON** under `data/processed/`: simple, readable for debugging, and loading it is fast enough for the time limit.
- **One folder per stage** (`src/index/`, `src/search/`, `src/answer/`, `src/llm/`, `src/evaluation/`, `src/models/`): each folder has one job, can be read and changed without touching the others, and maps directly to a CLI command.
- **Answer prompt:** passages are read back from the original files, sorted and merged when they touch; a system message tells the model to answer only from them and to say when it does not know; thinking mode is disabled and the answer is capped at 200 new tokens.

## Challenges faced

- **Code recall:** indexing only functions left out classes, constants and module-level code. Indexing the code between functions, identifier splitting and path words raised code recall above the threshold.
- **Tiny Markdown chunks:** recursive splitting produced chunks of a single line (the median was 24 characters), which score badly and barely overlap the expected sources. Merging consecutive small pieces fixed it.
- **Reaching the 80% threshold:** documentation recall hovered just under 80%, so I had to tweak many small things (BM25 `k1` and `b`, stopwords, stemming, path words, chunk size) and re-measure after each change until it passed.
- **Understanding the recall score:** I first had to work out how recall@k is computed (same file and IoU >= 0.05) before I could tell why a retrieved chunk was or was not counted. This is why I wrote my own `evaluate` command.
- **Small model:** Qwen3-0.6B gives short and sometimes wrong answers, and is slow on CPU. A restrictive system prompt, no thinking mode and a token cap keep answers focused and the runtime reasonable.
- **Speed:** scoring all questions of a dataset in a single pass over the index keeps retrieval well under the time limit.

## Example usage

Build the index, then search and answer a single question:

```bash
uv run python -m src index --max_chunk_size 2000
uv run python -m src search "How to configure the OpenAI server?" --k 5
uv run python -m src answer "How do I enable prefix caching?" --k 5
```

`search` prints one `file_path [first:last]` line per source.

Run the full evaluation flow on the documentation dataset, as the exam scripts do:

```bash
uv run python -m src search_dataset \
    --dataset_path data/datasets/UnansweredQuestions/dataset_docs_public.json \
    --k 10 --save_directory data/output/search_results/UnansweredQuestions
./moulinette evaluate_student_search_results \
    data/output/search_results/UnansweredQuestions/dataset_docs_public.json \
    data/datasets/AnsweredQuestions/dataset_docs_public.json \
    --k 10 --max_context_length 2000
uv run python -m src answer_dataset \
    --student_search_results_path data/output/search_results/UnansweredQuestions/dataset_docs_public.json \
    --save_directory data/output/search_results_and_answer/UnansweredQuestions
```

`search_dataset` writes a `StudentSearchResults` JSON file and `answer_dataset` a `StudentSearchResultsAndAnswer` one, both named after the input dataset:

```json
{
  "k": 10,
  "search_results": [
    {
      "question_id": "…",
      "question": "…",
      "retrieved_sources": [
        {
          "file_path": "data/raw/vllm-0.10.1/docs/…",
          "first_character_index": 0,
          "last_character_index": 1200
        }
      ],
      "answer": "…"
    }
  ]
}
```

(`answer` is only present in the output of `answer_dataset`.)

## Resources

- [vLLM documentation](https://docs.vllm.ai/)
- [Qwen3 model card](https://huggingface.co/Qwen/Qwen3-0.6B)
- [Axopen, *Comment fonctionne un RAG ?*](https://www.axopen.com/blog/2025/08/comment-fonctionne-un-rag/) (in French)
- [GeeksforGeeks, *What is BM25 (Best Matching 25) algorithm?*](https://www.geeksforgeeks.org/nlp/what-is-bm25-best-matching-25-algorithm/)
- [Python Fire](https://github.com/google/python-fire), [pydantic](https://docs.pydantic.dev/), [uv](https://docs.astral.sh/uv/), [Hugging Face Transformers](https://huggingface.co/docs/transformers), [tqdm](https://tqdm.github.io/)

**Use of AI:** AI assistants were used for explanations of RAG and BM25 concepts, for reviewing code, and for drafting and polishing documentation (including this README). The design, chunking and retrieval logic were written and tuned by the author, and every AI suggestion was reviewed and tested before being kept.
