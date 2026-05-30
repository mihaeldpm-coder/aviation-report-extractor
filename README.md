# Aviation Report Extractor v3.0

Upload airline annual report PDFs. Powered by Qwen AI (DashScope) for deep financial diagnosis, fuel hedging risk analysis, and C-suite grade research reports.

## Quick Start

### 1. Clone

```bash
git clone https://github.com/mihaeldpm-coder/aviation-report-extractor.git
cd aviation-report-extractor
```

### 2. Configure API Key

Copy .env.example to .env and fill in your [DashScope API Key](https://dashscope.console.aliyun.com/apiKey):

```
DASHSCOPE_API_KEY=your_key_here
QWEN_MODEL=qwen-plus
```

### 3. Install & Run

```bash
pip install -r requirements.txt
streamlit run app.py
```

Open **http://localhost:8501**, upload an airline PDF, and start analyzing.

A venv/ virtual environment is already included:

```powershell
.\venv\Scripts\activate   # Windows
source venv/bin/activate      # macOS/Linux
```

## Project Structure

```
aviation-report-extractor/
  app.py              Streamlit entry point
  config.py           Config from .env
  pdf_parser.py       PDF text extraction
  qwen_client.py      DashScope API client
  extraction.py       Structured data extraction
  charts.py           Plotly trend charts
  export.py           PDF/Word/Excel export
  ui_components.py    Custom Streamlit UI
  data_sources.py     Data source manager
  requirements.txt    Python dependencies
  .env.example        Env template
  frontend/           React + Vite + TypeScript
  tests/              Unit tests
```

## Tech Stack

| Layer | Tech |
|-------|------|
| Framework | [Streamlit](https://streamlit.io/) |
| AI | Qwen (DashScope API) / qwen-plus |
| Charts | Plotly |
| Frontend | React 19 + Vite 8 + TypeScript 6 + Tailwind 4 |
| PDF | pypdf |
| Export | WeasyPrint / python-docx / openpyxl |

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| DASHSCOPE_API_KEY | Qwen API Key (required) | - |
| QWEN_MODEL | Model name | qwen-plus |
| DASHSCOPE_BASE_URL | API endpoint | DashScope URL |
| QWEN_TIMEOUT | Request timeout (s) | 180 |
| QWEN_MAX_TOKENS | Max output tokens | 4096 |
| QWEN_TEMPERATURE | Generation temperature | 0.3 |
| MAX_PDF_CHARS | Max PDF chars to parse | 15000 |
| MAX_HISTORY | Max history entries | 5 |

## Frontend Dev (Optional)

React + Vite frontend for custom UI components:

```bash
cd frontend
npm install
npm run dev      # dev mode
npm run build    # production build
```

## Run Tests

```bash
pytest tests/ -v
```

## License

MIT