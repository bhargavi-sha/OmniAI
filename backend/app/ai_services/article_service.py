"""Article prompt construction and generation through the shared local LLM client."""

from backend.app.ai_services.chat_service import complete


ARTICLE_PROMPT = """Create an original article using the brief below.

Topic:
{topic}

Target audience: {audience}
Writing style: {style}
Target length: {length_guidance}
Output language: {language}

Requirements:
- Write every part, including headings and the summary, in {language}.
- Begin with one clear, engaging title as a level-one Markdown heading.
- Include an introduction, several informative level-two section headings with developed paragraphs, and a conclusion.
- Finish with a concise short summary under its own level-two heading.
- Match the requested audience, style, and target length as closely as practical.
- Keep claims appropriately qualified. Do not invent statistics, quotations, citations, or sources.
- Return only the finished article in Markdown, without commentary about these instructions."""


LENGTH_GUIDANCE = {
    "short": "about 400-600 words",
    "medium": "about 700-1,000 words",
    "long": "about 1,200-1,500 words",
}
MAX_OUTPUT_TOKENS = {"short": 900, "medium": 1500, "long": 2200}


def build_article_prompt(topic, audience, language, style, length):
    """Format the reusable article prompt with already validated input values."""
    return ARTICLE_PROMPT.format(
        topic=topic,
        audience=audience,
        language=language,
        style=style,
        length_guidance=LENGTH_GUIDANCE[length],
    )


def generate_article(topic, audience, language="English", style="Informative", length="medium"):
    """Generate an article using the application's one shared LM Studio service."""
    return complete(
        [
            {
                "role": "system",
                "content": (
                    "You are OmniAI's article writer. Follow the article brief carefully, "
                    "write naturally, and never claim to have consulted external sources."
                ),
            },
            {"role": "user", "content": build_article_prompt(topic, audience, language, style, length)},
        ],
        temperature=0.7,
        max_tokens=MAX_OUTPUT_TOKENS[length],
    )
