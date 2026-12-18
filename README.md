# RAG against the machine

A small retrieval-augmented generation (RAG) system over the [vLLM 0.10.1](https://github.com/vllm-project/vllm) repository.

It answers questions about vLLM's documentation and source code, entirely on your machine and from the command line.

```
 ┌────────────┐     ┌────────────┐     ┌────────────┐     ┌────────────┐
 │  INDEXING  │ ──► │ RETRIEVING │ ──► │ AUGMENTING │ ──► │ GENERATING │
 └────────────┘     └────────────┘     └────────────┘     └────────────┘
  chunk the          rank the           put the best       the LLM writes
  repository and     chunks against     passages and the   the answer from
  split into words   the question       question in a      those passages
                     (BM25)             prompt
```

| Stage | What happens | Command |
|---|---|---|
| **Indexing** | Split the repository's files into chunks and turn each chunk into normalized words | `index` |
| **Retrieving** | Rank the chunks against the question with BM25, implemented from scratch | `search`, `search_dataset` |
| **Augmenting** | Read the best passages from the original files and add them to the prompt with the question | `answer`, `answer_dataset` |
| **Generating** | A local LLM (`Qwen/Qwen3-0.6B`) writes the answer, using only those passages | `answer`, `answer_dataset` |

Retrieval is purely lexical, so no embedding model is needed, and `index`, `search` and `search_dataset` do not load the LLM at all.

## Requirements

- Python 3.13 or newer
- [uv](https://docs.astral.sh/uv/)
- About 2.5 GB of free RAM (the model is loaded in float32, which is faster on CPU)
- Network access **once**, to download the Qwen3-0.6B weights (about 1.2 GB, cached afterwards). Only `answer` and `answer_dataset` need them

Python dependencies (`fire`, `pydantic`, `torch`, `tqdm`, `transformers`) are declared in [pyproject.toml](pyproject.toml).

## Installation

```bash
make install        # same as: uv sync
```

## Data layout

The corpus and the datasets are shipped as zip archives in `compressed/`. The `data/` folder is git-ignored, so extract them after cloning:

```bash
mkdir -p data/raw data/datasets
unzip compressed/vllm-0.10.1.zip -d data/raw
unzip compressed/datasets.zip -d data
```

| Path | In the repo? | Content |
|---|---|---|
| `compressed/vllm-0.10.1.zip` | yes | The vLLM repository to index |
| `compressed/datasets.zip` | yes | The question datasets |
| `data/raw/vllm-0.10.1/` | no (extracted) | The vLLM repository to index |
| `data/datasets/` | no (extracted) | `AnsweredQuestions/` (with the expected sources) and `UnansweredQuestions/`, each with a docs file and a code file |
| `data/processed/index.json` | no (generated) | The index, written by `index` and read by `search` and `answer` |
| `data/output/` | no (generated) | Search and answer results |

After extracting, run `index` to create the index. The model weights are not in the repo: they are downloaded from Hugging Face the first time you run `answer` or `answer_dataset`.


## Usage

The command line is built with [Fire](https://github.com/google/python-fire). Every command has this form:

```bash
uv run python -m src <command> [arguments]
```

### `index`

Chunk the corpus, split every chunk into words, then write `data/processed/index.json`.

| Option | Default | Meaning |
|---|---|---|
| `--max_chunk_size` | `2000` | Maximum chunk length in characters |

```bash
uv run python -m src index --max_chunk_size=2000
```

Run it again whenever you change the chunking or the word processing: `search` only reads the saved words.

### `search`

Find the best passages for **one** question and print them as `file [first:last]`.

| Option | Default | Meaning |
|---|---|---|
| `"<question>"` | required | The question, as a single quoted argument |
| `--k` | `5` | Number of passages to return |

```bash
uv run python -m src search "where will i be able to see the benchmark results" --k 10
```

### `search_dataset`

Run the search for **every question** of a dataset and save the results.

| Option | Default | Meaning |
|---|---|---|
| `--dataset_path` | required | Dataset JSON file |
| `--save_directory` | `data/answers` | Where the result file is written |
| `--k` | `5` | Number of passages per question |

```bash
uv run python -m src search_dataset \
    --dataset_path data/datasets/UnansweredQuestions/dataset_docs_public.json \
    --save_directory data/output/search_results/UnansweredQuestions \
    --k 10
```

### `answer`

Search, then generate an answer from the retrieved passages.

| Option | Default | Meaning |
|---|---|---|
| `"<question>"` | required | The question, as a single quoted argument |
| `--k` | `5` | Number of passages given to the model |

```bash
uv run python -m src answer "how do I enable prefix caching?" --k 5
```

### `answer_dataset`

Generate an answer for **every question** of a saved search-results file.

| Option | Default | Meaning |
|---|---|---|
| `--student_search_results_path` | required | File written by `search_dataset` |
| `--save_directory` | required | Where the result file is written |

```bash
uv run python -m src answer_dataset \
    --student_search_results_path data/output/search_results/UnansweredQuestions/dataset_docs_public.json \
    --save_directory data/output/search_results_and_answer/UnansweredQuestions
```

`answer_dataset` skips a question whose generation fails instead of stopping, and prints how many questions were processed.

> **Note:** pass `--k` after the command name. The `Rag` class constructor takes no arguments, so Fire hands the flag to the command.

### Makefile shortcuts

| Target | Runs |
|---|---|
| `make install` | `uv sync` |
| `make index` | `index` |
| `make search` | `search` with a sample question and `--k 5` |
| `make search_dataset_docs` | `search_dataset` on the docs dataset, with `--k 10` |
| `make search_dataset_code` | `search_dataset` on the code dataset, with `--k 10` |
| `make answer` | `answer` with a sample question |
| `make answer_dataset_docs` | `answer_dataset` on the docs results |
| `make answer_dataset_code` | `answer_dataset` on the code results |
| `make evaluate_docs` | `evaluate` the docs search results |
| `make evaluate_code` | `evaluate` the code search results |
| `make run` | The command line with no command (prints Fire's help) |
| `make lint` | `flake8` and `mypy` |

### Output format

`search_dataset` writes one JSON file, named after the input dataset:

```json
{
  "k": 5,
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
      ]
    }
  ]
}
```

- `answer_dataset` writes the same structure, with an extra `"answer"` field on each result.
- The character indices refer to the **original file**, so a source can always be recovered with `text[first:last]`.


## How it works

### 1. Chunking (`src/index`)

Each chunk stores its file, its `first_char_index` and `last_char_index` in the original file, its text, and whether it is code.

| File type | Strategy |
|---|---|
| `.py` | Parsed with `ast`; **each function is one chunk**. A function longer than `max_chunk_size` is cut into fixed-size pieces |
| `.md`, `.txt` | Split recursively on separators, from coarse to fine: `\n# `, `\n## `, `\n### `, `\n\n`, `\n` (`.txt` files only use the last two). A piece still too long after the last separator is cut into fixed-size pieces |

**Merging small pieces.** When a section is too long and gets split on a finer separator, the resulting pieces are often tiny (a single line or paragraph). `merge_chunks` joins consecutive pieces back together as long as the result stays within `max_chunk_size`. Without it, the median documentation chunk was 24 characters long: such chunks score badly in BM25 and barely overlap the expected sources.

### 2. Word processing (`src/utils.py`, `src/index/indexing.py`)

Chunks and queries go through the same pipeline, so their words match:

1. Lowercase, then keep only runs of letters, digits and underscores (`[a-z0-9_]+`). Punctuation, backticks and line breaks never stick to a word, so `serve?`, `` `vllm` `` and `(gpu)` become `serve`, `vllm` and `gpu`.
2. Remove English stopwords, and replace a few accented letters by their ASCII equivalent.
3. Stem the words with a simple suffix rule (`s`, `ed`, `ing`), so that `requests` matches `request`.
4. For **code** chunks, also add the full identifiers (`max_model_len`) and their parts (`max`, `model`, `len`).
5. Add the words of the file path (for example `docs`, `cli`, `serve`) to every chunk.

The first version used the Qwen3 tokenizer here. It cuts words into sub-word pieces (`quant` + `ization`) that match all over the corpus. Switching to whole words was the biggest single gain in recall.

### 3. Retrieval (`src/search`)

- Chunks are ranked with **BM25**, with `k1 = 1.2` and `b = 0.5` (set in `calculate_BM25`).
- The index is scanned once, and the top `k` chunks are kept for every question at the same time, so a whole dataset is scored in a single pass.
- Exactly `k` passages are always returned. Dropping the ones whose score is far below the others would filter out weak matches, but the subject does not allow it.

### 4. Answering (`src/answer`, `src/llm`)

1. The retrieved ranges are read back from the original files, sorted by file and position, and merged when they touch or overlap.
2. The passages and the question go to Qwen3-0.6B through its chat template.
3. A system message tells the model to answer only from the documentation, and to say so when it cannot.
4. Thinking mode is disabled, and the answer is capped at 75 new tokens.


## Evaluation

### Built-in `evaluate` command

Compare a search-results file with the answered dataset and print Recall@1, @3, @5 and @10.

| Option | Meaning |
|---|---|
| `--student_search_results_path` | File written by `search_dataset` |
| `--dataset_path` | The matching file of `data/datasets/AnsweredQuestions/` |

```bash
uv run python -m src evaluate \
    --student_search_results_path data/output/search_results/UnansweredQuestions/dataset_docs_public.json \
    --dataset_path data/datasets/AnsweredQuestions/dataset_docs_public.json
```

A question counts as found at rank k when one of its first k passages comes from the right file and has an IoU (intersection over union) of at least 0.05 with the expected source. Results that fail validation count as not found.

### Official `moulinette`

The project ships with a `moulinette` binary. It is a Linux program, so run it on Linux or in WSL.

```bash
./moulinette evaluate_student_search_results \
    data/output/search_results/UnansweredQuestions/dataset_docs_public.json \
    data/datasets/AnsweredQuestions/dataset_docs_public.json \
    --k 5 --max_context_length 2000
```

It reports Recall@1, @3, @5 and @10. Run the search with `--k 10` to get a meaningful Recall@10.

### Results

Measured on the questions in `data/datasets2/` with the built-in `evaluate` command, after `index --max_chunk_size 2000` and `search_dataset --k 10`:

| Dataset | Questions | Recall@3 | Recall@5 | Recall@10 |
|---|---|---|---|---|
| Documentation | 100 | 80% | **83%** | 86% |
| Code | 99 | 52% | **60%** | 67% |

The code score is the weaker one, and improving it is the next goal (see [Future improvements](#future-improvements)). The pipeline was tuned on the questions in `data/datasets/`, so a hidden set may score a little lower.


## Project structure

```
src/
├── __main__.py        Command line (Fire) entry point
├── utils.py           Stopwords, stemming and identifier extraction
├── index/             Chunking, word processing, index writing
├── search/            BM25 search over the index
├── answer/            Prompt building and answer generation
├── llm/LLM.py         Qwen3 model wrapper (used for answering)
└── models/            Pydantic models for questions, sources and results
```

## Known limitations

- **Lexical search.** A question that shares no words with its answer will not be found.
- **Small model.** The 0.6B model runs on CPU, so answering a whole dataset is slow, and its answers are short and sometimes wrong.

## Future improvements

- **Embeddings.** Add a small sentence-embedding model next to BM25 and merge the two rankings (for example with reciprocal rank fusion). It would find passages that answer a question without sharing its words.

## Use of AI
 
AI was used only to help write the documentation (this README and the docstrings). The code was written without AI.
