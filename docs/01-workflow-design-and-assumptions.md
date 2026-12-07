# 1. Workflow Design, Explanation, Assumptions & Scaling Plan

## Plain-English Overview

Think of this workflow like a mini digital newsroom with **6 automatic stations** on a conveyor belt. You drop a **topic** onto the belt (from a web form, an automated webhook/API, or a command), and a few seconds later a ready-to-use **article (500–800 words)** plus a **matching visual image** come out the other end—saved neatly in a folder.

---

## Visual Workflow Diagram

```mermaid
flowchart LR
    A[Trigger Input<br/>Web Form / Webhook API / CLI] --> B[Step 1: Validate Topic<br/>Clean text & length check]
    B --> C[Step 2: Diversity Engine<br/>Check history.json & pick fresh<br/>Style + Angle + Visual Theme]
    C --> D[Step 3: Generate Written Content<br/>AI Text Provider<br/>Auto-Retry up to 3x]
    D --> E[Step 4: Word-Count Check<br/>Verify 500–800 words<br/>Auto-adjust if needed]
    E --> F[Step 5: Generate Visual Asset<br/>AI Image Provider<br/>Auto-Retry 3x + Safe Fallback]
    F --> G[Step 6: Save Output Bundle<br/>article.md + visual + metadata.json<br/>Update history.json]
```

*(Note: This exact 6-step blueprint also maps 1-to-1 to no-code platforms like **n8n**, **Make**, or **Zapier**—for example: Webhook Trigger → Read History/Code Node → OpenAI Chat Node → Word-Count IF Node → DALL-E Image Node → Google Drive/Notion Save Node.)*

---

## Step-by-Step Explanation

### Trigger (Input)
The workflow can start in **three simple ways**:
1. **Web Form** (`http://127.0.0.1:8000`) — Easy point-and-click form for non-technical users.
2. **Webhook / REST API** (`POST /api/generate`) — Lets external tools (Zapier, n8n, Google Forms, Slack, CRM) trigger the workflow automatically with JSON: `{"topic": "Your topic", "style": "auto"}`.
3. **Command Line / Batch Script** (`python workflow.py "Your topic"`) — Lets teams schedule or bulk-generate multiple topics.

### Step 1: Input Validation (`workflow.py`)
- Cleans extra spaces and checks that the topic is between 3 and 200 characters.
- If the input is empty or invalid, stops immediately with a friendly error message instead of wasting AI calls.

### Step 2: Diversity Engine (`diversity.py`)
To prevent every output from sounding or looking identical, the workflow reads **`history.json`** (its memory of recent runs) and rotates **three independent dimensions**:
1. **Content Style / Format** (4 supported formats):
   - *Practical Guide* (step-by-step playbook)
   - *Feature Article* (balanced explainer)
   - *Opinion / Point of View* (clear editorial stance)
   - *Trend Analysis* (emerging shifts & what comes next)
2. **Writing Angle** (5 editorial perspectives): *Practical Playbook*, *Myth vs. Reality*, *Strategic Overview*, *Human-Centered Lens*, *Future-Ready Outlook*.
3. **Visual Theme & Color Palette** (4 distinct art styles):
   - *Clean Editorial Illustration (Ocean & Coral)*
   - *Warm Geometric Isometric (Terracotta & Cream)*
   - *Minimalist Swiss Poster (Forest & Mint)*
   - *Modern Perspective Collage (Indigo & Amber)*

**Why this works well:** Even if a user enters the **exact same topic twice**, the diversity engine checks previous runs for that topic and picks a fresh style, angle, and visual theme.

### Step 3: Written Content Generation + Retry (`ai_providers.py` & `workflow.py`)
- Sends the topic + selected style + selected angle to the AI provider.
- **Two plug-and-play modes:**
  - **Demo Mode (default):** Runs 100% locally with zero API keys or cost so anyone can test or demo immediately.
  - **Live OpenAI Mode:** Calls OpenAI's Chat Completions API (`gpt-4o-mini` by default) when an `OPENAI_API_KEY` is provided.
- **Automatic Retry:** If a temporary failure happens (such as an API rate limit `HTTP 429`, server busy `5xx`, or brief network drop), the workflow automatically waits and retries up to **3 times** using **exponential backoff** (short pause, then longer pause) before failing.

### Step 4: Word-Count Guardrail (500–800 Words)
- Counts the words in the generated article body.
- Confirms it falls strictly within **500–800 words**.
- In Live AI mode, if the AI writes slightly too short or too long, the workflow automatically runs a quick trim/expand pass so the requirement is reliably met.

### Step 5: Visual Asset Generation + Retry + Safe Fallback
- Builds a clean, descriptive image prompt matching both the topic and the chosen visual theme (e.g., landscape editorial illustration, specific color palette, no cluttered text).
- In **Live OpenAI Mode**, generates a PNG image via `dall-e-3`. In **Demo Mode**, creates a custom 1200×630 editorial SVG illustration tailored to the topic, keywords, format badge, and visual motif.
- Includes **up to 3 automatic retries**, plus a **safe fallback**: if an external image service is completely down, the workflow logs the warning and generates a clean local SVG visual instead of losing the completed article.

### Step 6: Save Output Bundle & Log History
- Saves everything in a tidy folder (`outputs/<timestamp>-<topic>/`):
  - `article.md` — Ready-to-publish Markdown content with metadata header and image prompt
  - `visual.svg` (or `visual.png` in Live Mode) — The visual asset
  - `metadata.json` — Complete audit log (word count, timing, retries, style, visual theme)
- Updates `history.json` so the next run stays diverse.
- Verifies total runtime against the **5-minute (300s) SLA**: Demo Mode finishes in **< 1 second**; Live OpenAI Mode typically finishes in **20–45 seconds**.

---

## Key Design Decisions & Assumptions

| Area | Decision / Assumption | Why We Kept It Simple |
| :--- | :--- | :--- |
| **Zero external packages** | Built using only Python's built-in standard library (`http.server`, `urllib`, `json`). | A non-technical user never hits `pip install` or dependency errors—just run `start.bat` or `python server.py`. |
| **Dual Mode (Demo + Live)** | Includes an offline Demo Mode plus plug-in Live OpenAI Mode. | Reviewers and beginners can test every feature (including retries and diversity) immediately without buying an API key, while switching to real GPT + DALL-E takes one line in `.env`. |
| **Modular 4-file code layout** | Split into `diversity.py`, `ai_providers.py`, `workflow.py`, and `server.py`. | Swapping OpenAI for Claude, Gemini, or Flux only requires adding one class in `ai_providers.py` without touching the rest of the pipeline. |
| **Local JSON history** | Stores the last 50 runs in `history.json`. | Easy to inspect, human-readable, and requires no database setup for a prototype. |
| **Human-in-the-loop assumption** | Outputs are saved as ready-to-review bundles rather than auto-posted live to social media. | Content teams usually want a quick human check for brand accuracy before public publishing. |
| **Language & Format** | Assumes English-language Markdown articles and 16:9 header visuals. | Markdown pastes cleanly into WordPress, Notion, Ghost, Medium, and Google Docs. |

---

## How to Scale This for Large-Scale Content Generation

Right now the prototype handles **1 topic at a time** on a single laptop—perfect for testing and small teams. To scale to **hundreds or thousands of topics per day**, the same modular design upgrades smoothly in four simple steps:

1. **Add a Job Queue (Async Processing):**
   - Instead of making the caller wait while AI generates text and images, the webhook drops incoming topics into a queue (e.g., **Redis / BullMQ**, **AWS SQS**, or **n8n Queue Mode**).
   - Multiple worker instances pull topics from the queue in parallel (e.g., 10–50 topics generated at the same time).
2. **Move History & Outputs to Shared Cloud Storage:**
   - Replace local `history.json` with a shared database (**PostgreSQL / Supabase**) so all parallel workers share the same diversity memory.
   - Store generated articles and images in cloud object storage (**AWS S3 / Azure Blob / Google Cloud Storage**) and send a completion webhook or Slack notification when ready.
3. **Add Rate-Limit & Cost Controls:**
   - Configure per-minute rate limiters and token/image cost caps per team so batch runs do not hit provider quotas or cause surprise bills.
   - Cache or reuse similar research snippets when generating multi-part series.
4. **Add Automated Quality & Publishing Connectors:**
   - Plug in optional post-checks (brand voice check, plagiarism/fact check, image safety filter) and auto-create drafts in a CMS (WordPress, Contentful, Notion, HubSpot) via webhooks.
