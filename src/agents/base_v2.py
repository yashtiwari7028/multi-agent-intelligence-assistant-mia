"""
BaseAgent v2 - Production-Grade Abstract Base Class
====================================================

Uses Ollama (local) as the LLM backend with reasoning models.
Ollama runs open-source models locally — no API key required.

DEFAULT MODEL: llama3.2:3b (fast general-purpose model)
Pull it first: ollama pull llama3.2:3b

PATTERN:
- All agents inherit from this class
- They MUST implement: get_system_prompt(), execute()
- They GET for free: call_llm(), retry logic, logging, stats
"""

import os
import time
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional

from loguru import logger
from dotenv import load_dotenv
load_dotenv(override=True)


class BaseAgent(ABC):
    """
    Abstract base class for all agents in the multi-agent system.

    Design Decisions:
    -----------------
    1. ABC enforces contract: every agent MUST implement execute() and get_system_prompt()
    2. call_llm() is shared — no code duplication across agents
    3. Retry logic lives here so agents don't need to handle it
    4. Statistics tracking for monitoring & debugging

    Usage:
    ------
    class MyAgent(BaseAgent):
        def get_system_prompt(self) -> str:
            return "You are an expert at..."

        def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
            result = self.call_llm("Do something with " + state["query"])
            state["my_result"] = result
            return state
    """

    def __init__(
        self,
        name: str,
        model: str = "llama3.2:3b",
        temperature: float = 0.7,
        max_retries: int = 3,
    ):
        """
        Initialize the agent with Ollama LLM connection.

        Args:
            name: Human-readable agent name (e.g., "Researcher")
            model: Ollama model ID. Options:
                   - "deepseek-r1:7b"   → Reasoning model (default)
                   - "deepseek-r1:14b"  → Larger reasoning model
                   - "qwen3:8b"         → Qwen3 with thinking
                   - "llama3.1:8b"      → Fast general purpose
            temperature: Creativity level (0.0=deterministic, 1.0=creative)
            max_retries: Number of retry attempts on LLM failure
        """
        self.name = name
        self.model = model
        self.temperature = temperature
        self.max_retries = max_retries

        # Performance tracking
        self.call_count = 0
        self.total_time = 0.0
        self.error_count = 0

        # Setup LLM connection
        self.llm = self._setup_llm()

        logger.info(f"✅ {self.name} initialized | model={self.model} | temp={self.temperature}")

    def _setup_llm(self):
        """
        Configure the Ollama LLM client (local inference, no API key needed).

        Requires Ollama running at http://localhost:11434.
        Pull the model first: ollama pull deepseek-r1:7b

        Returns:
            Configured ChatOllama instance
        """
        from langchain_ollama import ChatOllama

        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

        return ChatOllama(
            model=self.model,
            temperature=self.temperature,
            base_url=base_url,
        )

    @abstractmethod
    def get_system_prompt(self) -> str:
        """
        Return the system-level instructions for this agent.

        Each agent has a different role/persona:
        - PlannerAgent: "You are an expert planner..."
        - ResearcherAgent: "You are an expert researcher..."

        This method is @abstractmethod, meaning child classes MUST implement it.
        """
        pass

    @abstractmethod
    def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the agent's core task.

        This is the main method every agent implements. The pattern is:
        1. Read inputs from state
        2. Do work (LLM calls, API calls, data processing)
        3. Write results back to state
        4. Set state["next_agent"] to route the workflow
        5. Return updated state

        Args:
            state: Shared state dict (AgentState TypedDict)

        Returns:
            Updated state with agent's contributions added
        """
        pass

    def call_llm(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """
        Call the LLM with automatic retry logic.

        This centralizes LLM communication so all agents benefit from:
        - Retry on failure (exponential backoff)
        - Performance tracking
        - Consistent error handling

        Args:
            prompt: The user message / task description
            system_prompt: Override system instructions (uses get_system_prompt() if None)

        Returns:
            LLM response as a string

        Raises:
            RuntimeError: If all retries are exhausted
        """
        from langchain_core.messages import HumanMessage, SystemMessage

        sys_prompt = system_prompt or self.get_system_prompt()
        messages = [
            SystemMessage(content=sys_prompt),
            HumanMessage(content=prompt),
        ]

        # Retry loop with exponential backoff
        for attempt in range(1, self.max_retries + 1):
            start_time = time.time()
            try:
                logger.debug(f"[{self.name}] LLM call attempt {attempt}/{self.max_retries}")

                response = self.llm.invoke(messages)
                content = response.content

                # Track successful call
                elapsed = time.time() - start_time
                self.call_count += 1
                self.total_time += elapsed

                logger.debug(f"[{self.name}] LLM responded in {elapsed:.2f}s | {len(content)} chars")
                return content

            except Exception as e:
                self.error_count += 1
                elapsed = time.time() - start_time

                if attempt < self.max_retries:
                    wait = 2 ** attempt  # Exponential backoff: 2s, 4s, 8s
                    logger.warning(
                        f"[{self.name}] LLM call failed (attempt {attempt}): {e} "
                        f"| Retrying in {wait}s..."
                    )
                    time.sleep(wait)
                else:
                    logger.error(f"[{self.name}] All {self.max_retries} retries exhausted: {e}")
                    raise RuntimeError(f"{self.name} LLM call failed after {self.max_retries} retries: {e}")

    def get_stats(self) -> Dict[str, Any]:
        """
        Return performance statistics for monitoring.

        Useful for:
        - Identifying slow agents
        - Tracking error rates
        - Cost estimation (calls × avg_tokens)
        """
        avg_time = self.total_time / max(self.call_count, 1)
        return {
            "agent": self.name,
            "model": self.model,
            "llm_calls": self.call_count,
            "total_time_sec": round(self.total_time, 2),
            "avg_time_sec": round(avg_time, 2),
            "errors": self.error_count,
        }
