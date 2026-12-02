import json, re
import anthropic
from ..config import settings

DISCLAIMER = "AI-generated advice, confirm with a horticulture officer."


class AdviceError(Exception):
    pass


def generate_advice(disease: str, species: str, context: str) -> dict:
    if not settings.anthropic_api_key:
        raise AdviceError("Anthropic API key is not configured")
    prompt = f"""You are an urban forestry assistant for Panvel, Maharashtra (tropical monsoon climate).
A {species} tree shows signs of: {disease}.
Site context: {context}
Reply with ONLY a JSON object (no markdown) with keys:
"cause" (string), "fertilizer" (list of strings), "treatment_steps" (list of strings),
"prevention" (list of strings), "removal_criteria" (string: when the tree should be cut down).
Be concise and practical."""
    try:
        client = anthropic.Anthropic(api_key=settings.anthropic_api_key, timeout=40)
        msg = client.messages.create(model=settings.anthropic_model, max_tokens=1200,
                                     messages=[{"role": "user", "content": prompt}])
        text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
        text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
        data = json.loads(text)
    except (anthropic.APIError, ValueError) as e:
        raise AdviceError(str(e)) from e
    data["disclaimer"] = DISCLAIMER
    return data
