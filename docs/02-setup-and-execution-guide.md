# 2. Setup and Execution Instructions (Beginner-Friendly)

No coding background or paid API key is needed to run this prototype!

## Fastest Way: Use the Public Web Prototype (0 Seconds Setup)
Simply open the live public link in any browser (desktop or mobile):
- **Live Public Prototype:** https://bagofchips16.github.io/ai-content-workflow-prototype/
- **URL Trigger Example (auto-runs a topic via link):** `https://bagofchips16.github.io/ai-content-workflow-prototype/?topic=Healthy+work+habits&style=auto`

Everything works directly in your browser (including PNG/SVG visual downloads, Markdown downloads, style diversity rotation, error retry simulation, and optional Live OpenAI API mode).

---

## Local Setup (Optional — Includes REST Webhook Server `POST /api/generate`)

### What You Need
- **Python 3.9 or higher** (already installed on most modern systems; check by running `python --version`).
- **No external packages to install** — the prototype uses only Python's built-in libraries.

---

## Option A: Run in Free Demo Mode (Fastest — Takes 30 Seconds)

### On Windows (One-Click)
1. Open the **`prototype`** folder.
2. Double-click **`start.bat`**.
3. A terminal window will appear and your web browser will automatically open **`http://127.0.0.1:8000`**.

### On Mac / Linux / Windows Terminal
1. Open a terminal inside the **`prototype`** folder.
2. Run:
   ```bash
   python server.py
   ```
3. Open your web browser and visit **`http://127.0.0.1:8000`**.

### How to Use the Web App
1. Type any topic into the **Topic** box (or click one of the 3 **Quick sample topics** buttons).
2. Leave **Content Style** on **Auto (Smart Diversity Rotation)** — or pick a specific style (*Practical Guide*, *Feature Article*, *Opinion*, or *Trend Analysis*).
3. *(Optional)* Check **"Test Error Handling"** to watch the prototype simulate a temporary AI error and automatically retry and recover!
4. Click **"Generate Content & Visual"**.
5. View your **500–800 word article**, **custom visual**, **word-count badge**, **execution log**, and **Recent Runs** diversity table.
6. Use the download buttons — or look inside `prototype/outputs/<run-folder>/` to find the saved `article.md`, `visual.svg`, and `metadata.json`.

---

## Option B: Connect Real OpenAI Models (Live AI Mode — Optional)

If you have an OpenAI API key and want real GPT text + DALL-E 3 images:

- **Quickest way (in the browser):** Click **"Optional: Connect your own OpenAI API Key"** on the web page and paste your `sk-...` key before clicking Generate (it is used only for that request and never saved to disk).
- **Saved way (for repeated runs):**
  1. Copy `prototype/.env.example` and rename the copy to `prototype/.env`.
  2. Open `.env` in Notepad and paste your key:
     ```env
     OPENAI_API_KEY=sk-your-real-key-here
     OPENAI_TEXT_MODEL=gpt-4o-mini
     OPENAI_IMAGE_MODEL=dall-e-3
     PORT=8000
     ```
  3. Restart `python server.py`. The top-right badge will switch to **Live OpenAI Mode**.

---

## Option C: Trigger via Webhook / API (For Automation Tools)

While `server.py` is running, any external tool (Zapier, Make, n8n, Postman, or curl) can trigger the workflow by sending a `POST` request to `http://127.0.0.1:8000/api/generate`.

### Example using `curl` (PowerShell / Terminal):
```bash
curl -X POST http://127.0.0.1:8000/api/generate \
  -H "Content-Type: application/json" \
  -d '{"topic": "Simple budgeting habits for young professionals", "style": "auto"}'
```

The API responds with JSON containing the generated title, word count, diversity choices, execution log, and download URLs for the article and visual image.

---

## Option D: Run from the Command Line (or Regenerate All 3 Samples)

- **Generate a single topic from terminal:**
  ```bash
  cd prototype
  python workflow.py "Healthy desk stretches for remote workers" --style auto
  ```
- **Regenerate all 3 submission samples into `samples/`:**
  ```bash
  cd prototype
  python run_samples.py
  ```

---

## Basic Troubleshooting

| Issue | Simple Fix |
| :--- | :--- |
| `'python' is not recognized` | Install Python from [python.org](https://www.python.org/downloads/) and check **"Add Python to PATH"** during setup. |
| `Address already in use` (port 8000 busy) | Set a different port before starting, e.g. `PORT=8080 python server.py`, then visit `http://127.0.0.1:8080`. |
| OpenAI key error (HTTP 401/429) | Double-check your key and billing credits on OpenAI, or clear the key to continue using free Demo Mode. |
