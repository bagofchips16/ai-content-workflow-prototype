"""
AI Providers for the Content Generation Workflow.

Two plug-and-play providers are included using ONLY Python's standard library:
  1. DemoProvider   - Works immediately offline with zero API keys or cost.
                      Produces genuine 550-700 word structured pieces and custom SVG visuals.
  2. OpenAIProvider - Calls the real OpenAI Chat Completions & Images APIs when
                      an OPENAI_API_KEY is supplied.
"""

from __future__ import annotations

import base64
import html
import json
import re
import urllib.error
import urllib.request
from typing import Any, Dict, List, Tuple


class TemporaryProviderError(RuntimeError):
    """Raised on transient failures (rate limits, timeouts, 5xx) that should be retried."""


def count_words(text: str) -> int:
    """Count words in Markdown content (excluding YAML front matter if present)."""
    body = re.sub(r"^---\s*\n.*?\n---\s*\n", "", text, flags=re.DOTALL)
    return len(re.findall(r"\b[\w'-]+\b", body))


def _extract_keywords(topic: str) -> List[str]:
    stop_words = {
        "the", "and", "for", "with", "that", "this", "from", "into", "how", "why",
        "what", "your", "their", "about", "using", "more", "less", "over", "under",
        "are", "can", "will", "not", "but", "our", "its", "of", "in", "on", "to", "a", "an",
    }
    words = [w.strip(".,!?:;\"'()") for w in topic.split()]
    keywords = [w for w in words if len(w) > 2 and w.lower() not in stop_words]
    if not keywords:
        keywords = ["Strategy", "Workflow", "Insights"]
    return keywords[:4]


def _wrap_svg_lines(text: str, max_chars: int = 28, max_lines: int = 3) -> List[str]:
    words = text.split()
    lines: List[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) <= max_chars:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
            if len(lines) == max_lines - 1:
                break
    if current and len(lines) < max_lines:
        lines.append(current)
    if len(" ".join(lines)) < len(text) and lines:
        lines[-1] = lines[-1][: max(0, max_chars - 3)].rstrip() + "..."
    return lines


def build_svg_visual(
    topic: str,
    title: str,
    style_label: str,
    angle_label: str,
    visual_theme: Dict[str, Any],
) -> bytes:
    """Generate a crisp 1200x630 editorial SVG illustration customized to topic & theme."""
    c = visual_theme["colors"]
    motif = visual_theme["motif"]
    keywords = _extract_keywords(topic)
    title_lines = _wrap_svg_lines(title, max_chars=26, max_lines=3)

    # Motif-specific right-hand illustration geometry so each visual theme looks genuinely distinct.
    if motif == "editorial_cards":
        artwork = f"""
        <g transform="translate(690, 95)">
          <rect x="35" y="15" width="380" height="250" rx="22" fill="{c['surface']}" stroke="{c['primary']}" stroke-opacity="0.35" stroke-width="2"/>
          <rect x="0" y="65" width="390" height="280" rx="24" fill="{c['surface']}" stroke="{c['accent']}" stroke-opacity="0.65" stroke-width="2.5"/>
          <circle cx="52" cy="115" r="18" fill="{c['accent']}"/>
          <rect x="86" y="102" width="160" height="12" rx="6" fill="{c['text']}" fill-opacity="0.9"/>
          <rect x="86" y="124" width="105" height="8" rx="4" fill="{c['muted']}" fill-opacity="0.6"/>
          <rect x="36" y="164" width="318" height="14" rx="7" fill="{c['primary']}" fill-opacity="0.35"/>
          <rect x="36" y="192" width="275" height="14" rx="7" fill="{c['primary']}" fill-opacity="0.22"/>
          <rect x="36" y="220" width="210" height="14" rx="7" fill="{c['primary']}" fill-opacity="0.16"/>
          <rect x="36" y="268" width="135" height="42" rx="21" fill="{c['primary']}"/>
          <circle cx="330" cy="288" r="26" fill="{c['accent']}" fill-opacity="0.2"/>
          <circle cx="330" cy="288" r="11" fill="{c['accent']}"/>
          <circle cx="405" cy="60" r="46" fill="{c['primary']}" fill-opacity="0.14"/>
          <circle cx="405" cy="60" r="18" fill="{c['primary']}" fill-opacity="0.45"/>
        </g>
        """
    elif motif == "isometric_blocks":
        artwork = f"""
        <g transform="translate(700, 90)">
          <circle cx="220" cy="220" r="185" fill="{c['primary']}" fill-opacity="0.12"/>
          <polygon points="220,70 360,145 220,220 80,145" fill="{c['primary']}" fill-opacity="0.9"/>
          <polygon points="80,145 220,220 220,335 80,260" fill="{c['accent']}" fill-opacity="0.88"/>
          <polygon points="360,145 220,220 220,335 360,260" fill="{c['text']}" fill-opacity="0.82"/>
          <polygon points="220,130 295,170 220,210 145,170" fill="{c['surface']}" fill-opacity="0.95"/>
          <circle cx="100" cy="95" r="24" fill="{c['accent']}" fill-opacity="0.25"/>
          <circle cx="355" cy="340" r="34" fill="{c['primary']}" fill-opacity="0.28"/>
          <rect x="65" y="370" width="310" height="16" rx="8" fill="{c['accent']}" fill-opacity="0.25"/>
          <rect x="120" y="398" width="200" height="12" rx="6" fill="{c['primary']}" fill-opacity="0.35"/>
        </g>
        """
    elif motif == "trend_waves":
        artwork = f"""
        <g transform="translate(680, 95)">
          <rect x="0" y="20" width="430" height="390" rx="28" fill="{c['surface']}" fill-opacity="0.55" stroke="{c['primary']}" stroke-opacity="0.4" stroke-width="2"/>
          <line x1="40" y1="330" x2="390" y2="330" stroke="{c['muted']}" stroke-opacity="0.4" stroke-width="2"/>
          <line x1="40" y1="250" x2="390" y2="250" stroke="{c['muted']}" stroke-opacity="0.22" stroke-width="1.5" stroke-dasharray="6 6"/>
          <line x1="40" y1="170" x2="390" y2="170" stroke="{c['muted']}" stroke-opacity="0.22" stroke-width="1.5" stroke-dasharray="6 6"/>
          <path d="M 45 310 C 115 295, 145 215, 210 225 C 275 235, 310 130, 385 95 L 385 330 L 45 330 Z" fill="{c['primary']}" fill-opacity="0.22"/>
          <path d="M 45 310 C 115 295, 145 215, 210 225 C 275 235, 310 130, 385 95" fill="none" stroke="{c['primary']}" stroke-width="6" stroke-linecap="round"/>
          <path d="M 45 322 C 130 315, 195 275, 255 255 C 315 235, 345 190, 385 165" fill="none" stroke="{c['accent']}" stroke-width="4" stroke-linecap="round" stroke-dasharray="10 8"/>
          <circle cx="210" cy="225" r="10" fill="{c['accent']}"/>
          <circle cx="385" cy="95" r="13" fill="{c['primary']}" stroke="{c['text']}" stroke-width="4"/>
          <rect x="45" y="58" width="120" height="28" rx="14" fill="{c['accent']}" fill-opacity="0.9"/>
        </g>
        """
    else:  # balance_split
        artwork = f"""
        <g transform="translate(690, 85)">
          <circle cx="215" cy="225" r="175" fill="{c['surface']}" stroke="{c['primary']}" stroke-opacity="0.5" stroke-width="2"/>
          <path d="M 215 50 A 175 175 0 0 1 215 400 Z" fill="{c['primary']}" fill-opacity="0.28"/>
          <circle cx="150" cy="180" r="56" fill="{c['accent']}" fill-opacity="0.88"/>
          <rect x="200" y="195" width="145" height="145" rx="28" fill="{c['text']}" fill-opacity="0.14" stroke="{c['text']}" stroke-opacity="0.45" stroke-width="2"/>
          <circle cx="272" cy="267" r="32" fill="{c['primary']}"/>
          <line x1="75" y1="355" x2="360" y2="105" stroke="{c['accent']}" stroke-width="4" stroke-linecap="round" stroke-opacity="0.75"/>
          <circle cx="355" cy="108" r="12" fill="{c['accent']}"/>
        </g>
        """

    title_tspans = ""
    base_y = 225
    for idx, line in enumerate(title_lines):
        escaped = html.escape(line)
        title_tspans += (
            f'<text x="72" y="{base_y + idx * 58}" font-family="Segoe UI, Arial, sans-serif" '
            f'font-size="44" font-weight="700" fill="{c["text"]}">{escaped}</text>\n'
        )

    pill_svg = ""
    pill_x = 72
    pill_y = 450
    for kw in keywords[:3]:
        label = html.escape(kw.capitalize())
        pill_w = max(92, len(label) * 11 + 34)
        pill_svg += (
            f'<rect x="{pill_x}" y="{pill_y}" width="{pill_w}" height="38" rx="19" '
            f'fill="{c["primary"]}" fill-opacity="0.18" stroke="{c["primary"]}" stroke-opacity="0.65" stroke-width="1.5"/>\n'
            f'<text x="{pill_x + pill_w / 2}" y="{pill_y + 24}" text-anchor="middle" '
            f'font-family="Segoe UI, Arial, sans-serif" font-size="16" font-weight="600" '
            f'fill="{c["text"]}">{label}</text>\n'
        )
        pill_x += pill_w + 14

    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630" role="img" aria-label="{html.escape(title)}">
  <defs>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{c['bg_start']}"/>
      <stop offset="100%" stop-color="{c['bg_end']}"/>
    </linearGradient>
  </defs>

  <rect width="1200" height="630" fill="url(#bgGrad)"/>
  <circle cx="95" cy="560" r="140" fill="{c['primary']}" fill-opacity="0.08"/>
  <circle cx="1120" cy="70" r="110" fill="{c['accent']}" fill-opacity="0.10"/>

  <!-- Format badge -->
  <rect x="72" y="76" width="235" height="40" rx="20" fill="{c['accent']}"/>
  <text x="189" y="102" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif"
        font-size="16" font-weight="700" letter-spacing="1" fill="#FFFFFF">{html.escape(style_label.upper())}</text>

  <!-- Main Title -->
  {title_tspans}

  <!-- Subtitle / Angle -->
  <text x="72" y="{base_y + len(title_lines) * 58 + 18}" font-family="Segoe UI, Arial, sans-serif"
        font-size="20" fill="{c['muted']}">Perspective: {html.escape(angle_label)}</text>

  <!-- Topic Keyword Pills -->
  {pill_svg}

  <!-- Footer Strip -->
  <line x1="72" y1="548" x2="620" y2="548" stroke="{c['muted']}" stroke-opacity="0.3" stroke-width="1.5"/>
  <text x="72" y="582" font-family="Segoe UI, Arial, sans-serif" font-size="15" fill="{c['muted']}">
    AI Content Generation Workflow  •  Theme: {html.escape(visual_theme['label'])}
  </text>

  <!-- Visual Motif Artwork -->
  {artwork}
</svg>
"""
    return svg.encode("utf-8")


class DemoProvider:
    """Zero-dependency offline AI simulator so anyone can test and demo immediately."""

    name = "Demo Mode (Offline Built-in Generator)"

    def __init__(self, simulate_error: bool = False):
        self.simulate_error = simulate_error
        self._text_attempts = 0
        self._image_attempts = 0

    def generate_article(self, topic: str, profile: Dict[str, Any]) -> Dict[str, str]:
        self._text_attempts += 1
        if self.simulate_error and self._text_attempts == 1:
            raise TemporaryProviderError(
                "Simulated temporary API rate limit (HTTP 429) during text generation."
            )

        style_id = profile["style"]["id"]
        angle_label = profile["angle"]["label"]
        visual_style = profile["visual_theme"]["prompt_style"]
        clean_topic = topic.strip()
        topic_title = clean_topic[0].upper() + clean_topic[1:] if clean_topic else "Modern Workflows"

        if style_id == "guide":
            title = f"A Practical Guide to {topic_title}"
            markdown = self._build_guide(topic_title, clean_topic, angle_label)
        elif style_id == "trend_analysis":
            title = f"{topic_title}: Key Trends Shaping the Next 24 Months"
            markdown = self._build_trend_analysis(topic_title, clean_topic, angle_label)
        elif style_id == "opinion":
            if clean_topic.lower().startswith(("why ", "how ", "what ")):
                title = f"{topic_title}: A Practical Point of View"
            else:
                title = f"Why Most Teams Get {topic_title} Wrong — and What to Do Instead"
            markdown = self._build_opinion(title, clean_topic, angle_label)
        else:
            title = f"Understanding {topic_title}: What Matters Most Today"
            markdown = self._build_article(topic_title, clean_topic, angle_label)

        image_prompt = (
            f"Create an editorial header illustration representing '{clean_topic}' "
            f"for a {profile['style']['label'].lower()} framed through a {angle_label.lower()} lens. "
            f"Visual direction: {visual_style}. Avoid watermarks, logos, or unreadable text."
        )
        return {
            "title": title,
            "content": markdown.strip(),
            "image_prompt": image_prompt,
        }

    def generate_image(
        self, topic: str, title: str, image_prompt: str, profile: Dict[str, Any]
    ) -> Tuple[bytes, str]:
        self._image_attempts += 1
        svg_bytes = build_svg_visual(
            topic=topic,
            title=title,
            style_label=profile["style"]["label"],
            angle_label=profile["angle"]["label"],
            visual_theme=profile["visual_theme"],
        )
        return svg_bytes, "svg"

    def _build_guide(self, title_topic: str, topic: str, angle: str) -> str:
        return f"""# A Practical Guide to {title_topic}

**Overview:** Many people talk about {topic}, yet few turn good intentions into a repeatable routine. Framed through a **{angle}** lens, this step-by-step guide breaks the subject down into clear, manageable actions you can apply right away without specialized tools or complex jargon.

## Why {title_topic} Matters Now

When teams or individuals ignore {topic}, small daily friction quietly compounds into missed deadlines, wasted budget, and avoidable stress. The good news is that meaningful improvement rarely requires a massive overhaul. In most cases, a few consistent habits outperform ambitious one-off initiatives that fade after two weeks.

Before changing anything, take ten minutes to observe how things currently work. Write down the top three moments where confusion, delay, or rework shows up. That short baseline gives you a concrete starting point and prevents you from solving the wrong problem.

## Step 1: Define One Clear Outcome

Strong execution starts with a plain-English goal. Instead of aiming for vague progress around {topic}, choose one observable result you want to see within thirty days. Ask two simple questions:

1. **What should feel easier or faster?** Identify the exact bottleneck people complain about most.
2. **How will we know it worked?** Pick one simple signal—such as hours saved, fewer back-and-forth messages, or higher quality output—that anyone can check in two minutes.

Keeping the scope narrow builds early confidence and makes it obvious whether your changes are helping.

## Step 2: Build a Simple, Repeatable Checklist

Consistency beats heroics. Turn your approach to {topic} into a short five-step checklist that anyone on the team can follow on a busy Tuesday afternoon. Document who owns each step, what inputs are needed before starting, and what "done" looks like.

Avoid hiding rules inside long manuals nobody reads. Keep the checklist visible right where the work happens—inside a shared template, form, or project board. Whenever someone asks a recurring question, refine the checklist by one sentence rather than adding another meeting.

## Step 3: Add Light Guardrails and Smart Automation

Once the manual routine works smoothly, automate the repetitive pieces. Use simple templates, scheduled reminders, or automated summaries so people spend their energy on judgment and creativity rather than copy-pasting status updates.

Remember a core rule of healthy systems: automate the predictable parts, and keep a human checkpoint for decisions that affect customers, budgets, or reputation. A quick two-minute review catches mistakes far more cheaply than fixing them after launch.

## Step 4: Review Weekly and Adjust

Treat your new approach to {topic} as a living experiment. At the end of each week, gather brief feedback with three prompts:

- What saved time or reduced confusion this week?
- Where did people hesitate or fall back into old habits?
- What single small tweak should we test next week?

Small weekly adjustments keep the workflow realistic as priorities shift. Over a single quarter, those modest refinements add up to a noticeably calmer, faster, and more reliable operation.

## Your First 48-Hour Action Plan

Do not wait for a perfect roadmap or a big committee approval before getting started. Pick one small, everyday corner of {topic}, run the four steps above on a single real task, and share the finished result with one colleague or stakeholder for honest feedback. Write down what felt smooth and what felt clunky while the experience is still fresh.

Momentum grows from seeing a simple, understandable system work once, then repeating it until it becomes second nature. When people see real time saved in the first week, adoption spreads naturally across the rest of the team without heavy top-down enforcement.
"""

    def _build_trend_analysis(self, title_topic: str, topic: str, angle: str) -> str:
        return f"""# {title_topic}: Key Trends Shaping the Next 24 Months

**Executive Summary:** Across industries, {topic} is moving quickly from an experimental side project to an everyday operational expectation. Viewed through a **{angle}** perspective, this trend analysis examines why the shift is accelerating, which patterns are sticking, what risks deserve attention, and how forward-looking teams are preparing today.

## The Big Shift Underway

Only a few years ago, conversations about {topic} were largely theoretical or limited to early adopters with large budgets and dedicated technical staff. Today, accessible tools, changing customer expectations, and tighter operating margins have pushed the topic straight to the center of everyday planning for organizations of every size.

What makes the current wave different is practicality. Decision-makers are no longer impressed by flashy demonstrations alone; they want dependable workflows that integrate cleanly into daily operations, stay within predictable costs, and produce measurable value within weeks rather than years. That shift from novelty to reliability is reshaping how budgets and priorities are set.

## Three Forces Driving Adoption

Several converging shifts explain why {topic} is gaining real momentum right now:

1. **Lower barriers to entry:** Modern platforms, modular APIs, and guided templates allow smaller teams to achieve results that once required specialist departments and months of setup.
2. **Rising expectations for speed and personalization:** Audiences, customers, and internal stakeholders increasingly expect tailored, timely outputs without sacrificing accuracy, clarity, or brand voice.
3. **Focus on repeatable quality:** Rather than treating each project as a one-off craft effort, leaders are designing structured systems that maintain a consistent standard even when volume scales up tenfold.

Together, these forces reward teams that combine human judgment with clear, repeatable processes rather than relying on manual heroics.

## Emerging Patterns to Watch

Looking across recent case studies and practitioner reports, three clear patterns stand out around {topic}:

- **From isolated tools to connected workflows:** Teams are linking intake forms, automated generation, quality checks, and publishing into single end-to-end pipelines instead of juggling disconnected apps and spreadsheets.
- **Built-in diversity and quality guardrails:** As output volume increases, sameness and generic results become real risks. Smarter teams build automatic variation, validation rules, and human review directly into their pipelines.
- **Transparent metrics over vanity numbers:** Leaders are shifting from measuring raw activity toward tracking cycle time, error recovery, audience engagement, and hours returned to high-value creative work.

## Key Risks and Bottlenecks

Rapid adoption also brings predictable pitfalls. Over-automating without clear standards can flood channels with repetitive or off-brand material that weakens audience trust. Similarly, adopting overly complex platforms before clarifying basic goals often creates maintenance headaches that stall team adoption.

Privacy, factual accuracy, and clear human accountability remain essential. The teams navigating {topic} most effectively establish lightweight review rules early so speed never undermines quality or credibility.

## How to Prepare Over the Next Quarter

You do not need to predict every future twist to stay ahead. Start by auditing where {topic} already touches your current processes, launch one small end-to-end pilot with clear quality checks, and document what you learn in plain language so others can build on it.

Organizations that treat the next 12 to 24 months as a steady cycle of small, measured improvements will build a durable advantage—staying flexible as tools evolve while keeping their people firmly in control of direction, ethics, and quality.
"""

    def _build_opinion(self, headline: str, topic: str, angle: str) -> str:
        return f"""# {headline}

**Point of View:** Almost every discussion about {topic} starts with tools, features, or buzzwords. Through a **{angle}** lens, that emphasis misses the real reason initiatives succeed or fail: clarity of purpose always beats complexity of technology.

## The Trap of Starting With Complexity

Whenever a subject like {topic} becomes popular, the first instinct is to reach for the most elaborate solution available. Teams spend weeks comparing dashboards, wiring intricate rules, and debating rare edge cases—yet the everyday problem they set out to solve barely moves at all.

This happens because complexity feels productive. Intricate diagrams look impressive in slide decks, even when everyday users quietly work around the system because it feels intimidating or slow. In reality, a simple, transparent workflow that people genuinely understand and trust will beat a sophisticated platform that sits half-used every single time.

## What Actually Separates Great Results From Noise

Look closely at the teams getting standout outcomes with {topic}, and you will notice a surprisingly modest pattern. They are not chasing every headline or rebuilding their stack every month. Instead, they focus relentlessly on three fundamentals:

1. **Clear inputs:** They define exactly what information is needed at the very beginning so the rest of the process does not rely on guesswork or endless follow-up emails.
2. **Distinctive voice and variety:** They refuse to settle for repetitive, cookie-cutter output. Even when using templates or automation, they intentionally vary structure, framing, and visual style so each piece feels fresh.
3. **Calm error handling:** They assume things will occasionally go wrong—an external service slows down, a network call drops, or an input is incomplete—and design graceful retries and fallbacks from day one.

None of these habits require a massive budget or a specialized engineering department. They require discipline, clear thinking, and genuine respect for the people who will read or rely on the final result.

## Why "Good Enough and Fast" Is No Longer Enough

There is a tempting argument that speed alone wins in {topic}. Produce more, publish faster, and let sheer volume do the heavy lifting. That shortcut might create a brief burst of activity on a dashboard, but audiences, customers, and internal teams notice quickly when substance drops.

Trust takes months to earn and moments to lose. When output feels rushed, generic, or disconnected from real human needs, people stop paying attention. Real leverage comes from using smart workflows to handle the repetitive heavy lifting so humans have *more* time to sharpen the core idea, verify the facts, and add genuine insight that automation alone cannot replicate.

## A Better Way Forward

If you want to rethink {topic} without getting lost in hype, flip the usual order of work. Start with the reader or end user and work backward. Ask what would make the result genuinely useful, easy to scan, and worth sharing with a colleague.

Then build the smallest working version of your workflow that delivers that standard reliably. Test it on three real examples, inspect every output honestly, fix the rough edges, and only add extra complexity when real usage proves it is needed.

Progress in {topic} does not belong to whoever adopts the flashiest setup first. It belongs to the teams that keep things understandable, stay intentional about quality, and design systems built for real people.
"""

    def _build_article(self, title_topic: str, topic: str, angle: str) -> str:
        return f"""# Understanding {title_topic}: What Matters Most Today

**Introduction:** Whether you are hearing about {topic} for the first time or looking to refine an existing approach, the subject can feel crowded with competing advice and technical jargon. Using a **{angle}** perspective, this article cuts through the noise to explain how it works, why it matters, and what makes it succeed in everyday practice.

## Putting {title_topic} in Plain Context

At its core, {topic} is about turning scattered manual effort into clear, dependable results. For decades, achieving consistent quality meant choosing between two uncomfortable options: invest heavy manual hours into every single piece of work, or cut corners to keep up with growing demand.

Modern workflows change that trade-off dramatically. By combining clear structure, thoughtful creative direction, and targeted automation, even a small team can deliver polished outcomes quickly while preserving the human judgment and empathy that make work genuinely valuable.

## The Core Building Blocks

Behind every smooth approach to {topic}, four straightforward elements work together behind the scenes:

- **A clean starting trigger:** Work begins from one predictable input—such as a simple web form, scheduled prompt, or API request—so nothing gets lost across scattered emails and chat threads.
- **Intentional variety:** Rather than repeating the same layout, headline style, or tone every single time, smart systems rotate formats, perspectives, and visual treatments to keep audiences engaged.
- **Built-in quality checks:** Simple automated guardrails verify length, completeness, and structure before anything is handed off, reviewed, or published.
- **Resilient recovery:** When a temporary hiccup occurs, automatic retries and safe fallbacks keep the pipeline moving smoothly without forcing someone to start over from scratch.

Each element is simple to understand on its own, yet together they turn an unpredictable, time-consuming task into a dependable everyday capability.

## What Good Looks Like in Everyday Practice

Consider how much calmer a team's week feels when {topic} runs smoothly. Instead of scrambling at the last minute to gather scattered notes, rewrite uneven drafts, or hunt down matching visuals, contributors start with a well-structured package ready for quick human polish.

That shift changes how people spend their best hours. Less energy goes into repetitive setup, formatting, and chasing status updates, and more energy goes into verifying accuracy, tailoring real examples to the audience, and exploring fresh creative ideas. Over time, both output consistency and team morale improve noticeably.

## Common Pitfalls to Avoid

Even well-intentioned efforts around {topic} can stumble if a few basic habits are skipped. Trying to automate a messy, unclear process before clarifying the desired outcome simply produces confusion faster. Likewise, skipping periodic reviews makes it easy for small inaccuracies, outdated assumptions, or stale templates to linger unnoticed.

The remedy is straightforward: keep the workflow modular so individual steps are easy to inspect and update, document your assumptions in plain language that anyone can follow, and invite regular feedback from the people who actually read or use the final output.

## Key Takeaway

You do not need an advanced technical background to benefit from {topic}. Start with one clear goal, keep each step simple and transparent, and focus on steady reliability before chasing scale. With those basics in place, the system becomes a quiet, trustworthy partner that grows smoothly alongside your team's needs.
"""


class OpenAIProvider:
    """Real OpenAI API provider using only Python's built-in urllib (no pip installs required)."""

    name = "Live AI Mode (OpenAI API)"

    def __init__(
        self,
        api_key: str,
        text_model: str = "gpt-4o-mini",
        image_model: str = "dall-e-3",
        timeout: int = 90,
    ):
        self.api_key = api_key.strip()
        self.text_model = text_model
        self.image_model = image_model
        self.timeout = timeout

    def _post_json(self, url: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=body,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            if exc.code in (429, 500, 502, 503, 504):
                raise TemporaryProviderError(f"OpenAI temporary HTTP {exc.code}: {err_body[:200]}") from exc
            raise RuntimeError(f"OpenAI HTTP {exc.code}: {err_body[:240]}") from exc
        except urllib.error.URLError as exc:
            raise TemporaryProviderError(f"Network error contacting OpenAI: {exc.reason}") from exc

    def generate_article(self, topic: str, profile: Dict[str, Any]) -> Dict[str, str]:
        style = profile["style"]
        angle = profile["angle"]
        visual = profile["visual_theme"]

        system_prompt = (
            "You are an expert editorial content creator. Return ONLY valid JSON with three keys: "
            '"title" (string), "content" (Markdown string between 550 and 720 words, strictly within 500-800 words, '
            'with a clear # heading, short intro, 3-5 ## subheadings, and a concise conclusion), and '
            '"image_prompt" (a detailed, safe prompt for generating a matching header illustration without text overlays).'
        )
        user_prompt = (
            f"Topic: {topic}\n"
            f"Content format: {style['label']} ({style['description']})\n"
            f"Writing angle: {angle['label']} ({angle['guidance']})\n"
            f"Visual style direction for image_prompt: {visual['prompt_style']}\n"
            "Keep the writing clear, engaging, and accessible to a general reader. "
            "Make sure the body of 'content' is strictly between 550 and 720 words."
        )

        data = self._post_json(
            "https://api.openai.com/v1/chat/completions",
            {
                "model": self.text_model,
                "response_format": {"type": "json_object"},
                "temperature": 0.8,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            },
        )
        raw = data["choices"][0]["message"]["content"]
        parsed = json.loads(raw)
        return {
            "title": str(parsed.get("title") or topic).strip(),
            "content": str(parsed.get("content") or "").strip(),
            "image_prompt": str(parsed.get("image_prompt") or f"Editorial illustration about {topic}").strip(),
        }

    def adjust_word_count(self, content: str, current_words: int) -> str:
        direction = "expand" if current_words < 500 else "trim"
        data = self._post_json(
            "https://api.openai.com/v1/chat/completions",
            {
                "model": self.text_model,
                "temperature": 0.4,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "Revise the Markdown article so it is strictly between 560 and 720 words "
                            "while keeping all headings, quality, and meaning. Return ONLY the Markdown."
                        ),
                    },
                    {
                        "role": "user",
                        "content": f"Current word count is {current_words}. Please {direction} it cleanly:\n\n{content}",
                    },
                ],
            },
        )
        return str(data["choices"][0]["message"]["content"]).strip()

    def generate_image(
        self, topic: str, title: str, image_prompt: str, profile: Dict[str, Any]
    ) -> Tuple[bytes, str]:
        data = self._post_json(
            "https://api.openai.com/v1/images/generations",
            {
                "model": self.image_model,
                "prompt": image_prompt,
                "size": "1792x1024" if self.image_model == "dall-e-3" else "1024x1024",
                "response_format": "b64_json",
            },
        )
        b64 = data["data"][0]["b64_json"]
        return base64.b64decode(b64), "png"
