import re
import textwrap

def extract_keywords(headline: str) -> list[str]:
    """
    Extract 2-3 strong keywords from the headline for image search.
    Removes common stopwords and uses only meaningful words.
    """
    stopwords = {
        "the", "is", "in", "at", "of", "on", "and", "a", "to", "with", 
        "for", "as", "by", "an", "this", "that", "it", "from", "are",
        "was", "were", "be", "has", "have", "had", "not", "but", "or",
        "their", "there", "about", "which", "would", "these", "other",
        "after", "under", "over", "into", "like", "through", "when", "how",
        "some", "such", "those", "what", "where", "who", "why", "will", "your"
    }
    
    words = [w.lower() for w in re.findall(r'\b[a-zA-Z]{4,}\b', headline)]
    keywords = [w for w in words if w not in stopwords]
    
    result: list[str] = []
    for i in range(min(3, len(keywords))):
        result.append(keywords[i])
        
    return result

def clean_headline(headline: str, max_words: int = 7) -> str:
    """
    Limit headline to 5-7 words max for extreme punchiness.
    Gracefully drops dangling prepositions at the cut-off point.
    """
    words = headline.split()
    if len(words) <= max_words:
        return headline
        
    chopped: list[str] = []
    for i in range(min(max_words, len(words))):
        chopped.append(words[i])
    
    dangling = {"a", "an", "the", "in", "on", "at", "to", "for", "of", "and", "or", "with", "is", "are", "by"}
    while chopped and chopped[-1].lower() in dangling:
        chopped.pop()
        
    return " ".join(chopped) + "..."

def wrap_headline(text: str) -> str:
    """Force a headline into precisely two lines max to prevent layout spillage."""
    lines = textwrap.wrap(text, width=18)
    selected = [lines[i] for i in range(min(2, len(lines)))]
    return "\n".join(selected)

def clean_description(text: str) -> str:
    """Clamp the description down to a single clean 45-character sentence."""
    s = text.split(".")[0]
    s = textwrap.shorten(s, width=45, placeholder="...")
    if not s.endswith(("...", ".")):
        s += "."
    return s

def format_content(content: str) -> str:
    """Force a massive layout-safe 5-line context paragraph wrap."""
    lines = textwrap.wrap(content, width=40)
    selected = [lines[i] for i in range(min(5, len(lines)))]
    return "\n".join(selected)
