from dataclasses import dataclass

from app.domain.retrieval import RetrievedChunk

SYSTEM_PROMPT = (
    "你是一个严谨的知识库问答助手。"
    "只能依据用户给出的「参考资料」回答问题，不得使用资料之外的知识。"
    "如果资料中找不到答案，直接回答「根据现有资料无法回答该问题」，不要猜测。"
    "使用中文回答，并在引用某条资料时用方括号标注编号，例如 [1]。"
)
NO_CONTENT_ANSWER = "根据现有资料无法回答该问题"


@dataclass(frozen=True)
class Answer:
    question: str
    content: str
    citations: list[RetrievedChunk]


def build_user_prompt(
    question: str, chunks: list[RetrievedChunk], max_context_chars: int
) -> tuple[str, list[RetrievedChunk]]:
    """
    构建用户提示，包含问题和参考资料
    """
    used: list[RetrievedChunk] = []
    blocks: list[str] = []
    budget = max_context_chars

    for chunk in chunks:
        block = f"[{len(used) + 1}] 来源：{chunk.filename}\n{chunk.content}"

        if len(block) > budget and used:
            break
        blocks.append(block[:budget])
        used.append(chunk)
        budget -= len(block)
        if budget <= 0:
            break

    content = "\n\n".join(blocks)
    prompt = f"参考资料：\n{content}\n\n问题：{question}"
    return prompt, used
