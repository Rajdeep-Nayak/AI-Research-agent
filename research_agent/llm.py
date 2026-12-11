"""A thin seam between the graph and the model, so tests can run without an API key."""

from typing import Protocol, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class LLM(Protocol):
    def structured(self, system: str, user: str, schema: type[T]) -> T: ...

    def text(self, system: str, user: str) -> str: ...


class OpenAILLM:
    """Default LLM backed by langchain-openai. Any LangChain chat model with structured output works."""

    def __init__(self, model: str | None = None, temperature: float = 0.2):
        from langchain_openai import ChatOpenAI

        from research_agent.config import settings

        self._chat = ChatOpenAI(model=model or settings.chat_model, temperature=temperature)

    def structured(self, system: str, user: str, schema: type[T]) -> T:
        return self._chat.with_structured_output(schema).invoke(
            [("system", system), ("user", user)]
        )

    def text(self, system: str, user: str) -> str:
        return self._chat.invoke([("system", system), ("user", user)]).content
