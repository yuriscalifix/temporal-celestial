# KNR Auto AI Agent

This project implements the KNR Auto AI Agent "Max" using Pydantic AI (concepts), LangGraph, and Python Telegram Bot.

## Setup

1.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```

2.  Create `.env` file from `.env.example` and add your Telegram Token and Pinecone API Key (if available, otherwise mock is used).
    ```bash
    cp .env.example .env
    ```

3.  Run the bot:
    ```bash
    python main.py
    ```

## Structure

-   `message_agent/`: Contains the core agent logic.
    -   `agent.py`: LangGraph state machine and node logic.
    -   `models.py`: Pydantic models for state and output.
    -   `prompts.py`: System prompt and instructions.
    -   `tools.py`: Mock Pinecone Assistant tool.
-   `telegram_bot/`: Telegram bot interface.
-   `main.py`: Entry point.

## Features

-   **State Machine**: Follows the strict flow: GREETING -> INTAKE -> YEAR_CHECK -> LOOKUP -> PARTS_LINK/ADVISE -> CONFIRM -> END.
-   **Guardrails**: Implements all requested safety checks (Zero Hallucination, Price Sanity, URL Whitelist).
-   **Mock Pinecone**: Simulates Pinecone Assistant responses for testing (e.g., "Haval H6", "Oil", "6Q0-615-301").
-   **Telegram Integration**: Handles user sessions and sends formatted responses.
