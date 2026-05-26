import json

from openai import AsyncOpenAI


async def judge_question(
    question_body: str,
    question_points: float,
    grading_prompt: str | None,
    answer: str,
    confidence: str,
    evidence: list[str],
    openai_base: str,
    openai_key: str,
    openai_model: str,
) -> tuple[float, str]:
    client = AsyncOpenAI(api_key=openai_key, base_url=openai_base)

    system = grading_prompt or (
        "You are a strict but fair hackathon grader. "
        "Evaluate the candidate's answer and return a JSON object with "
        '{"score": <float>, "reasoning": "<explanation>"}. '
        "Score must be between 0 and the maximum points."
    )

    user_msg = f"""Question: {question_body}
Maximum points: {question_points}
Candidate answer: {answer}
Confidence: {confidence}
Evidence types: {", ".join(evidence) if evidence else "none"}

Return only valid JSON: {{"score": <float 0-{question_points}>, "reasoning": "<brief explanation>"}}"""

    response = await client.chat.completions.create(
        model=openai_model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user_msg},
        ],
        response_format={"type": "json_object"},
        temperature=0,
    )

    raw = json.loads(response.choices[0].message.content)
    score = float(raw.get("score", 0))
    score = max(0.0, min(score, question_points))
    reasoning = str(raw.get("reasoning", ""))
    return score, reasoning
