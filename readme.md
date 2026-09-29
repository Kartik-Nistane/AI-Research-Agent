# ResearchFlow

ResearchFlow is a Python research assistant that turns a natural-language question into a short, source-backed answer. It uses a local Ollama language model for planning, analysis, and synthesis, and uses Tavily for web search. The workflow is implemented as a LangGraph state graph and can be run from a Streamlit interface or the command line.

## What The Project Does

For every research question, the application:

1. Creates a research plan and focused search queries.
2. Searches the web with Tavily.
3. Removes duplicate URLs and stores the returned source title, URL, content, and score.
4. Extracts key insights from the collected source content.
5. Produces a final answer and a list of citations.
6. Streams the progress of each graph node in the Streamlit interface.

The project is designed for exploratory research and summarization. It does not guarantee that every source is authoritative, current, or correct. Review the cited sources before using an answer for an important decision.

## Main Features

- Local LLM execution through Ollama and `gemma3:4b`.
- Web search through the Tavily API.
- LangGraph orchestration with explicit planner, search, analysis, synthesis, and end nodes.
- URL deduplication across search results.
- JSON-first prompts with fallback behavior when the model returns invalid JSON.
- Streamlit UI with live node output and a final report.
- CLI entry point for one-off questions.
- Pydantic source models and a typed `ResearchState`.
- Unit and integration tests for the UI stream and API contract.

## Project Structure

```text
.
├── app.py                         # Streamlit application and streaming adapter
├── run_app.py                     # Streamlit launcher used by the project script
├── pyproject.toml                 # Project metadata and dependencies
├── requirement.txt                # Exported/pinned environment packages
├── howtorunproject                # Short run command reference
├── readme.md                      # Project documentation
├── src/research_agent/
│   ├── config.py                  # Environment loading and Ollama model
│   ├── main.py                    # CLI workflow runner
│   ├── server.py                  # Uvicorn server entry point
│   ├── graph/
│   │   ├── builder.py             # LangGraph construction and compilation
│   │   ├── nodes.py               # Planner, search, analysis, synthesis, end
│   │   └── state.py               # ResearchState and Source definitions
│   ├── prompts/prompt.py          # Planner prompt template
│   └── tools/tools.py             # Tavily search tool
└── tests/
		├── test_streamlit_ui.py      # Streaming UI adapter test
		└── test_integration.py       # API health, research, and contact tests
```

## Requirements

- Windows, macOS, or Linux.
- Python 3.12 or newer.
- An Ollama installation with the `gemma3:4b` model available locally.
- A Tavily API key.
- `uv` is recommended because the repository contains a `uv.lock` file. `pip` can also be used.

## Installation

### Option 1: Use uv

From the repository root:

```powershell
uv sync
```

This creates or updates the project environment from `pyproject.toml` and `uv.lock`.

### Option 2: Use pip

Create and activate a virtual environment, then install the declared dependencies:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
```

If PowerShell blocks activation, run the commands through an already activated environment or adjust the execution policy according to your machine's policy.

## Configure Ollama

The application creates a `ChatOllama` client in `src/research_agent/config.py` with this model name:

```text
gemma3:4b
```

Install Ollama, start its local service, and download the model:

```powershell
ollama serve
ollama pull gemma3:4b
```

Keep the Ollama service running whenever a research request is made. The planner, analyzer, and synthesizer all call this local model.

## Configure Tavily

Create a `.env` file in the repository root:

```dotenv
TAVILY_API_KEY=your_tavily_api_key
```

`python-dotenv` loads this file when `research_agent.config` is imported. The Tavily tool reads `TAVILY_API_KEY` when it executes a search. Never commit the `.env` file or expose the API key in source control.

## Run The Streamlit Application

The Streamlit UI is the primary user-facing interface. Start it from the repository root with either command:

```powershell
uv run streamlit run app.py
```

or:

```powershell
uv run python run_app.py
```

With a pip-installed environment, use:

```powershell
streamlit run app.py
```

Open the local URL printed by Streamlit, enter a research question, and select **Run research**. The page displays live updates from the graph and then renders the final answer and citations.

## Run The CLI

Run a question as a positional argument:

```powershell
uv run research-agent "What are the latest trends in AI research?"
```

The same command can use the `--query` option:

```powershell
uv run research-agent --query "How does retrieval-augmented generation work?"
```

Limit the configured iteration value with `--max-iterations`:

```powershell
uv run research-agent --query "Explain solar energy storage" --max-iterations 5
```

The CLI prints the final answer followed by the collected source URLs. If no question is supplied, it asks for one interactively.

The equivalent module command is:

```powershell
uv run python -m research_agent.main "What is LangGraph?"
```

## How The Search Agent Works

The project calls the search stage `search_node`; it is the search agent in the workflow.

### 1. Planning

`planner_node` sends the question to Ollama using the prompt in `src/research_agent/prompts/prompt.py`. The model is asked to return JSON with:

```json
{
	"research_goal": "the objective to answer",
	"outline": ["major angle 1", "major angle 2"],
	"search_queries": ["focused web query 1", "focused web query 2"]
}
```

The generated `search_queries` list is stored in the graph state. If the model response is not valid JSON, the application falls back to using the original question as one search query.

### 2. Calling Tavily

For each planned query, `search_node` invokes the LangChain tool:

```python
search_tavily.invoke({"query": query, "max_results": 5})
```

The tool trims the query, requires `TAVILY_API_KEY`, limits results to between 1 and 5, and calls Tavily. Each result is normalized to a dictionary containing `title`, `url`, `content`, and `score`.

### 3. Deduplicating and storing sources

The search node uses a set of URLs so that the same page returned for multiple queries is stored only once. The normalized results are converted to `Source` objects and written to `ResearchState.sources`.

### 4. Analyzing sources

`analyze_node` sends each source title, URL, and content to Ollama. Content is flattened and limited to 1,800 characters per source before it is added to the analysis prompt. The model is asked for JSON containing `key_insights` and `citations`.

If analysis fails or the model returns invalid JSON, the application creates fallback insights from the first three source snippets and uses the source URLs as citations.

### 5. Synthesizing the answer

`synthesize_node` combines the original question, extracted insights, and citations. It asks Ollama for an answer, key findings, and source URLs. Invalid or empty model output is handled with a fallback answer based on the available insights, or a message explaining that there were not enough sources.

## Workflow Architecture

```mermaid
flowchart LR
		A([START]) --> B[Planner node]
		B --> C[Search node]
		C --> D[Analyze node]
		D --> E[Synthesize node]
		E --> F[End node]
		F --> G([END])
		B -. Ollama .-> H[(Local gemma3:4b)]
		D -. Ollama .-> H
		E -. Ollama .-> H
		C -. Tavily API .-> I[(Web search)]
```

The current graph is a linear pipeline. Although `ResearchState` contains `next_action`, `iteration`, and `max_iterations`, the builder currently connects each node with fixed edges and does not loop conditionally.

## Research State

The typed state in `src/research_agent/graph/state.py` contains:

| Field | Purpose |
| --- | --- |
| `messages` | LangChain human and AI messages used during model calls |
| `question` | The cleaned user question |
| `search_queries` | Queries created by the planner |
| `sources` | Deduplicated Tavily results as `Source` objects |
| `research_notes` | Progress notes and planning information |
| `key_insights` | Findings extracted from the sources |
| `final_answer` | The synthesized answer |
| `citations` | Unique source URLs |
| `iteration` | Number of completed node stages |
| `max_iterations` | Configured iteration limit value |
| `is_complete` | Whether synthesis has completed |
| `next_action` | The logical next stage name |

## Streamlit Data Flow

1. `app.py` receives the text area question.
2. `build_research_state` creates the initial state.
3. `stream_research` builds the graph and calls `graph.stream(..., stream_mode="updates")`.
4. Each node update is converted into an event containing a node name and state payload.
5. `stream_research_ui` filters the payload to useful research fields and displays it.
6. The synthesis event supplies the final answer.
7. `build_full_project_report` renders the answer in the final output area.

## Running Tests

Install the test runner if it is not already available, then run:

```powershell
uv run python -m unittest discover -s tests -p "test_*.py"
```

The Streamlit test replaces the real graph with a fake graph and verifies that node updates are emitted. The integration tests expect an API module with `create_app`, and check health, research, and contact routes.

## API Status

`src/research_agent/server.py` contains a Uvicorn entry point and imports `app` from `research_agent.api`. The current repository does not contain the referenced `src/research_agent/api.py` source file, so the API server and its integration tests cannot run until that module is restored or implemented.

The intended server command is:

```powershell
uv run python -m research_agent.server --host 127.0.0.1 --port 5000
```

The tests document the expected routes as `GET /api/health`, `POST /api/research`, and `POST /api/contact`, but their request and response behavior should be treated as an intended contract until the API module is present.

## Troubleshooting

### `TAVILY_API_KEY is not set`

Confirm that `.env` is in the repository root, the variable name is exactly `TAVILY_API_KEY`, and the process was restarted after editing the file.

### Ollama connection or model errors

Confirm that Ollama is running and that the model exists:

```powershell
ollama list
ollama run gemma3:4b
```

### No sources are returned

Check the Tavily key, network access, and the generated query. The workflow continues with an empty-source fallback, but the answer may be less useful.

### `pytest` is not recognized

The repository does not declare `pytest` as a dependency. Use the standard-library command shown in the testing section, or install pytest separately if you prefer pytest-style execution.

### Import errors when running modules

Use `uv run ...` from the repository root, or activate the virtual environment where the project was installed with `pip install -e .`.

## Technology Stack

- Python 3.12+
- LangChain and LangChain Core
- LangGraph
- Ollama through `langchain-ollama`
- Gemma 3 4B local model
- Tavily web search
- Streamlit
- FastAPI and Uvicorn for the intended API layer
- Pydantic for source and state-related validation
- python-dotenv for local environment configuration

## Limitations And Future Improvements

- The graph currently runs one fixed pass and does not use conditional retries or iterative research loops.
- The `max_iterations` field is accepted and stored, but the graph builder does not currently enforce it.
- Search and model failures are converted into fallbacks in several nodes, which keeps the UI alive but can hide the original failure unless logs are added.
- Source quality, freshness, and citation correctness are not independently verified.
- The missing `research_agent.api` module needs to be restored before the server entry point and API integration tests can be used.
- A future version could add source ranking, domain filters, configurable Ollama models, persistent research history, retries, and a completed API implementation.

## License

No license file is currently included in the repository. Add a license before distributing the project outside its intended development environment.
