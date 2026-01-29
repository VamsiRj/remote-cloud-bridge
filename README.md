# AI Compliance Monitoring System

A Streamlit-based AI-powered compliance monitoring system that combines rule-based detection, Segregation of Duties (SoD) checks, and ML anomaly detection with natural language explanations powered by Google's Gemini.

## 🏗️ Architecture

The project follows **clean architecture** principles with clear separation of concerns:

```
ai-compliance/
├── app.py                    # Application entry point
├── policies.yaml             # Compliance policies configuration
├── requirements.txt          # Python dependencies
├── .env.example             # Environment variables template
│
├── core/                    # Business logic (no external dependencies)
│   ├── __init__.py
│   ├── models.py           # Domain models (AlertType, Alert, Policy, Transaction)
│   ├── config.py           # Detection configuration
│   ├── rules_engine.py     # Rule-based compliance checks
│   ├── sod_engine.py       # Segregation of Duties checks
│   ├── features.py         # Feature engineering for ML
│   ├── anomaly_detector.py # IsolationForest anomaly detection
│   └── fuse.py             # Alert fusion logic
│
├── adapters/               # External integrations & I/O
│   ├── __init__.py
│   ├── data_sources/
│   │   ├── __init__.py
│   │   └── synthetic.py    # Synthetic data generator
│   ├── llm/
│   │   ├── __init__.py
│   │   └── gemini_client.py # Google Gemini LLM client
│   └── rag/
│       ├── __init__.py
│       └── keyword_retriever.py # Keyword-based policy retrieval
│
├── application/            # Use-cases & orchestration
│   ├── __init__.py
│   ├── detect_usecase.py   # Detection pipeline orchestration
│   ├── explain_usecase.py  # Explanation generation orchestration
│   └── services.py         # ComplianceService façade
│
├── ui/                     # User interface layer
│   ├── __init__.py
│   └── streamlit_app.py    # Streamlit UI implementation
│
└── data/                   # Data generation utilities
    └── synthetic_generator.py
```

## 🎯 Key Components

### Core Layer

- **rules_engine.py**: Evaluates transactions against configurable policies
- **sod_engine.py**: Detects Segregation of Duties violations (self-approval, role conflicts)
- **features.py**: Engineers features for anomaly detection (temporal, vendor-relative metrics)
- **anomaly_detector.py**: `IsolationForestDetector` class wrapping sklearn pipeline
- **fuse.py**: Combines alerts from all detection sources with deduplication

### Adapters Layer

- **synthetic.py**: Generates realistic transaction/user data for demos
- **gemini_client.py**: Gemini API client with fallback handling and model selection
- **keyword_retriever.py**: `PolicyRAG` class for keyword-based policy search (no embeddings)

### Application Layer

- **detect_usecase.py**: Orchestrates feature engineering → anomaly detection → rules → SoD → fusion
- **explain_usecase.py**: Orchestrates RAG retrieval + Gemini explanation generation
- **services.py**: `ComplianceService` - main façade wiring all dependencies

### UI Layer

- **streamlit_app.py**: Streamlit-based web interface for compliance monitoring with interactive dashboards, alert management, and explanation generation

## 🚀 Getting Started

### Prerequisites

- Python 3.8+
- Google Gemini API key ([Get one here](https://ai.google.dev/))

### Installation

1. **Clone the repository**

```bash
cd ai-compliance
```

2. **Install dependencies**

```bash
pip install -r requirements.txt
```

3. **Configure environment**

```bash
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY
```

4. **Run the application**

```bash
streamlit run app.py
```

## 📊 Features

### Detection Engines

1. **Rule-Based Detection**
   - Approval threshold violations
   - Control bypass detection
   - Invoice splitting detection (day-bucket aggregation)

2. **SoD Checks**
   - Self-approval detection
   - Forbidden role combinations
   - Configurable role-based rules

3. **ML Anomaly Detection**
   - Isolation Forest algorithm
   - Features: temporal patterns, vendor statistics, approval limits
   - Configurable contamination and percentile thresholds

### Explainability

- **Keyword RAG**: Retrieves relevant policy chunks without embeddings
- **Gemini Explanations**: Generates audit-ready narratives with:
  - Policy context
  - Evidence summary
  - Recommended actions
- **Fallback Mode**: Template-based explanations if LLM unavailable

### UI Features

- Transaction browser (latest 200)
- Alert filtering (severity, type)
- Interactive drilldown with Gemini explanations
- Reviewer feedback capture (simulated)

## ⚙️ Configuration

### Detection Parameters

Edit [core/config.py](core/config.py):

```python
@dataclass
class DetectionConfig:
    iforest_contamination: float = 0.03  # Expected outlier proportion
    ml_percentile: int = 97              # Anomaly score threshold
    enable_rules: bool = True            # Toggle rule engine
    enable_sod: bool = True              # Toggle SoD checks
    enable_anomaly: bool = True          # Toggle ML detection
```

### Policies

Edit [policies.yaml](policies.yaml) to add/modify compliance rules:

```yaml
policies:
  - policy_id: "POL-APPROVAL-001"
    name: "Approval Threshold by Role"
    severity: "High"
    rule_expression: "amount > approval_limit"
    policy_text: "Transactions must be within role-based approval limits."
```

## 🧪 Testing

Run basic import verification:

```python
from core.features import build
from core.anomaly_detector import IsolationForestDetector
from adapters.rag.keyword_retriever import PolicyRAG
from adapters.llm.gemini_client import explain_alert_with_policy
from application.services import ComplianceService
```

## 🔄 Refactoring History

This codebase was refactored from a monolithic structure (`modules/*`) to clean architecture:

- ✅ Core business logic isolated from I/O
- ✅ Use-case orchestration in application layer
- ✅ Thin UI layer (Streamlit)
- ✅ Dependency injection via `ComplianceService`
- ✅ **Zero behavior changes** - all detection logic preserved

## 📝 Development

### Adding a New Detection Engine

1. Create engine in `core/` (e.g., `core/ml_classifier.py`)
2. Add to `application/detect_usecase.py` orchestration
3. Update `core/fuse.py` to include new alerts
4. Add configuration to `core/config.py`

### Adding a New Adapter

1. Create adapter in `adapters/` subdirectory
2. Define interface in `core/` if needed
3. Wire into `application/services.py`

## 🛡️ Security Notes

- `eval()` used in rules engine is sandboxed (context-only, no builtins)
- Gemini API key should never be committed (use `.env`)
- Synthetic data only - no real PII

## 📄 License

(Add your license here)

## 🤝 Contributing

(Add contribution guidelines)

## 🙏 Acknowledgments

- Built with Streamlit, scikit-learn, Google Gemini
- Free-tier friendly (keyword RAG, no embeddings)
