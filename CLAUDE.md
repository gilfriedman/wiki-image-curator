# Wiki Image Curator

## Project Vision

Wiki Image Curator is an educational open-source project that explores how modern AI systems can assist Wikipedia editors in discovering suitable images from Wikimedia Commons.

The project is intentionally designed as a learning journey rather than a production-ready application.

The long-term goal is to build an AI-powered assistant that helps human editors:

- discover candidate images
- explain why images are relevant
- rank competing images
- identify missing lead images
- eventually identify cases where an existing lead image could be improved

The system should never edit Wikipedia automatically.

Human editors always remain responsible for reviewing recommendations.

---

# Philosophy

The project follows several principles:

1. Build incrementally.
2. Prefer simple deterministic solutions before AI.
3. Introduce one AI capability at a time.
4. Keep every stage functional.
5. Design clean interfaces so AI components can later replace rule-based components.

---

# Learning Goals

This project is mainly an excuse to learn modern AI engineering around Wikimedia.

Topics include:

- MediaWiki API
- Wikimedia Commons API
- Wikidata
- Python project architecture
- HTTP APIs
- Pydantic
- Testing
- Image metadata
- Retrieval
- Embeddings
- CLIP
- Vision-language models
- Tool calling
- Agentic workflows
- MCP
- Evaluation

The emphasis is on understanding systems rather than merely producing code.

---

# High-Level Roadmap

## Stage 1

Read data.

Input:

Hebrew Wikipedia article title

Output:

- article metadata
- Wikidata entity
- lead image existence
- Commons category
- candidate images

No AI.

---

## Stage 2

Rule-based ranking.

Rank candidate images using metadata such as:

- title similarity
- aliases
- Commons category
- coordinates
- image size
- MIME type
- language links

Still no AI.

---

## Stage 3

LLM metadata ranking.

Use an LLM to rank candidates based only on:

- article summary
- metadata
- descriptions
- categories

The LLM should explain every score.

---

## Stage 4

Visual understanding.

Introduce multimodal models.

Possible technologies:

- CLIP
- SigLIP
- GPT Vision
- Gemini
- Qwen-VL

Now the model can inspect images themselves rather than relying only on metadata.

---

## Stage 5

Embeddings.

Experiment with semantic retrieval.

Possible future ideas:

- image embeddings
- text embeddings
- visual search
- semantic Commons search
- duplicate detection

---

## Stage 6

Agent.

Transform the application into an autonomous planner.

Possible tools:

- Wikipedia search
- Wikidata lookup
- Commons search
- Commons category lookup
- Coordinate search
- LLM ranking
- Vision inspection

The agent decides which search strategy to execute.

---

## Stage 7

Image quality assessment.

Determine whether an existing lead image could be improved.

Potential evaluation criteria:

- relevance
- visibility
- sharpness
- framing
- distractions
- encyclopedic usefulness
- recency
- uniqueness

---

# Non Goals

The project is NOT trying to:

- generate Wikipedia articles
- automatically edit Wikimedia projects
- replace human editors
- train foundation models

---

# Code Style

- Keep functions small.
- Prefer composition over inheritance.
- Type everything.
- Avoid premature abstractions.
- Every module should have one clear responsibility.
- Every new feature should include tests where practical.

---

# AI Philosophy

AI should assist decision making.

It should not silently make irreversible decisions.

The project should always be explainable.

Whenever possible, deterministic logic should complement AI rather than be replaced by it.

---

# Future Research Ideas

- Detect missing Wikidata properties.
- Find Commons images for Wikidata items.
- Semantic Commons search.
- Commons image recommendation using CLIP.
- Vision-based quality scoring.
- Automatic explanation of why an image fits an article.
- Detect outdated lead images.
- Cross-language comparison of lead images.
- MCP server exposing Wikimedia tools.

---

# Git Conventions

- Commit and push with the personal identity `Gil Friedman <gil.s.friedman@gmail.com>`, never the work identity. This repo has a local `git config` override enforcing it.