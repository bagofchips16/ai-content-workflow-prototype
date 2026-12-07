# 3. Short Demo Video Script (2–3 Minutes, Plain English)

A recorded screen demonstration of the live prototype is included in **`demo/workflow-demo.webm`**.
If you would like to record your own voiceover (using Loom, Zoom, Clipchamp, or OBS), simply read the friendly script below while clicking through the web app at `http://127.0.0.1:8000`.

---

## Narration Script

### 0:00 – 0:25 | Introduction & Problem
> "Hi everyone! Today I'm demonstrating my simple prototype for the **AI-Powered Content Generation Workflow**.
> The goal is straightforward: a content team enters just a **topic**, and the workflow automatically produces two things in well under 5 minutes:
> 1. A structured **500 to 800 word written piece**, and
> 2. A **relevant visual asset**, while making sure repeated runs stay diverse and errors are handled gracefully."

### 0:25 – 0:55 | Walkthrough of the 6-Step Pipeline
> "Here is the local prototype running at `localhost:8000`. It works via this web form, via a JSON webhook API (`/api/generate`), or via the command line.
> Right below the form, you can see our 6 automated steps:
> 1. Validate the topic
> 2. Pick a diverse style, angle, and visual color theme based on past runs
> 3. Generate the written draft with automatic retries
> 4. Verify the 500 to 800 word count
> 5. Generate the matching visual asset with a safe fallback
> 6. Save the complete bundle (`article.md`, visual image, and `metadata.json`)."

### 0:55 – 1:35 | Live Run #1 (Topic → Guide + Visual)
> "Let's test it live. I'll click our first topic — *'Reducing AI-era meeting overload for remote teams'* — leave Style on **Auto**, and click **Generate Content & Visual**.
> Watch the 6 steps complete in less than a second!
> We immediately get a verified **600+ word Practical Guide**, a matching editorial illustration, download links, and the full step-by-step execution log."

### 1:35 – 2:15 | Live Run #2 & #3 (Diversity + Error Retry Proof)
> "Now let's test two key requirements at once: **diversity** and **error handling**.
> I'll pick a second topic — *'Smart home solar and battery savings'* — and click Generate. Notice that the workflow automatically rotated to a completely different format (**Trend Analysis**) and a completely different visual theme and color palette!
> Next, for our third topic — *'Simplifying customer onboarding for small businesses'* — I'll check **Test Error Handling**, which simulates a temporary AI rate-limit error.
> When I click Generate, the workflow catches the failure, pauses briefly, **automatically retries**, and succeeds on attempt 2 — which you can see right here in the yellow recovery badge and execution log."

### 2:15 – 2:45 | Wrap-Up & Scalability
> "Scrolling down to the **Recent Runs** table, you can clearly see all three topics side by side with different formats, writing angles, and visual styles — all verified between 500 and 800 words and completed in seconds.
> Finally, because the code is modular, connecting real OpenAI GPT and DALL-E models just takes pasting an API key, and scaling to hundreds of topics per day simply adds a job queue and cloud storage in front of these same 6 steps. Thanks for watching!"
