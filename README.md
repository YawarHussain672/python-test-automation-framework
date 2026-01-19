# Python Test Automation Framework

A modular, configuration-driven test automation framework for interacting with a mock load balancer API. This framework demonstrates parallel task execution, YAML-based configuration, and a structured 4-stage test workflow.

## Features

- **Configuration-Driven**: All settings, credentials, and test cases defined in YAML files
- **Parallel Execution**: Execute multiple test cases simultaneously using `ThreadPoolExecutor`
- **Modular Design**: Clean separation of concerns with dedicated modules for API, parsing, stages, and execution
- **4-Stage Workflow**: Pre-Fetcher → Pre-Validation → Task/Trigger → Post-Validation
- **Mock Connections**: Stubbed SSH and RDP connection handlers for demonstration

## Project Structure

```
python test automation framework/
├── config/
│   ├── config.yaml          # API endpoints, credentials, execution settings
│   └── test_cases.yaml       # Test case definitions and mock connection config
├── src/
│   ├── __init__.py
│   ├── config_parser.py      # YAML configuration parsing utilities
│   ├── api_client.py         # HTTP client with authentication
│   ├── mock_connections.py   # Mock SSH/RDP connection handlers
│   ├── stages.py             # 4-stage test workflow implementation
│   └── test_executor.py      # Parallel/sequential test execution
├── main.py                    # CLI entry point
├── requirements.txt           # Python dependencies
└── README.md                  # This file
```

## Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

## Installation

1. **Clone or navigate to the project directory:**
   ```powershell
   cd "c:\Users\hussa\python test automation framework"
   ```

2. **Create a virtual environment (recommended):**
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

3. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

## Configuration

### API Configuration (`config/config.yaml`)

Configure the API base URL, endpoints, authentication credentials, and execution settings:

```yaml
api:
  base_url: "https://semantic-brandea-banao-dc049ed0.koyeb.app"
  endpoints:
    register: "/register"
    login: "/login1"
    tenants: "/api/tenant"
    virtual_services: "/api/virtualservice"
    service_engines: "/api/serviceengine"
  timeout: 30
  retry_count: 3

auth:
  username: "your_username"
  password: "your_password"

execution:
  max_workers: 4
  parallel_enabled: true
```

### Test Cases (`config/test_cases.yaml`)

Define test cases with the 4-stage workflow:

```yaml
test_cases:
  - name: "Disable Virtual Service Test"
    enabled: true
    target:
      virtual_service_name: "backend-vs-t1r_1000-1"
    stages:
      pre_fetcher:
        enabled: true
        actions: [fetch_tenants, fetch_virtual_services, fetch_service_engines]
      pre_validation:
        enabled: true
        validations:
          - field: "enabled"
            expected_value: true
      task_trigger:
        enabled: true
        method: "PUT"
        payload: { enabled: false }
      post_validation:
        enabled: true
        validations:
          - field: "enabled"
            expected_value: false
```

## Usage

### Basic Execution

Run all enabled test cases in parallel:

```powershell
python main.py
```

### Sequential Execution

Run tests one at a time:

```powershell
python main.py --sequential
```

### Run Specific Test Case

Run only a specific test case by index (0-based):

```powershell
python main.py --test-case 0
```

### Skip Mock Connection Tests

Run without mock SSH/RDP tests:

```powershell
python main.py --skip-mock-connections
```

### Verbose Logging

Enable debug-level logging:

```powershell
python main.py --verbose
```

### Custom Configuration Directory

Use a custom configuration directory:

```powershell
python main.py --config "path/to/custom/config"
```

## Execution Workflow

The framework executes each test case through 4 stages:

### 1. Pre-Fetcher Stage
- Fetches all tenants, virtual services, and service engines from the API
- Logs counts and names of each resource type

### 2. Pre-Validation Stage
- Locates the target Virtual Service by name
- Validates that the resource is in the expected initial state
- Example: Verify `enabled: true` before disabling

### 3. Task/Trigger Stage
- Executes the main action (e.g., PUT request)
- Sends the configured payload to modify the resource
- Example: Set `enabled: false` to disable a Virtual Service

### 4. Post-Validation Stage
- Fetches the current state of the resource
- Validates that the expected change was applied
- Example: Verify `enabled: false` after disabling

## Mock Connection Components

The framework includes mock SSH and RDP handlers for demonstration:

```python
# SSH Mock Example
MOCK_SSH: Connecting to host 192.168.1.10...
MOCK_SSH: Successfully connected to 192.168.1.10
MOCK_SSH: Executing command: ls -la
MOCK_SSH: Command executed successfully

# RDP Mock Example
MOCK_RDP: Initiating remote desktop connection to 192.168.1.20...
MOCK_RDP: Remote desktop session established with 192.168.1.20
MOCK_RDP: Validating remote connection...
MOCK_RDP: Connection is active and responsive
```

## API Authentication

The framework handles authentication automatically:

1. **Register**: Creates a new user account (or proceeds if user exists)
2. **Login**: Obtains a Bearer token using Basic Auth
3. **API Calls**: Uses Bearer token for all subsequent requests

## Example Output

```
╔══════════════════════════════════════════════════════════════════════════════╗
║              TEST AUTOMATION FRAMEWORK v1.0.0                                ║
║              Mock Load Balancer API Testing                                  ║
╚══════════════════════════════════════════════════════════════════════════════╝

📁 Loading Configurations...
   ✓ Configuration loaded successfully

🔍 Validating Configuration...
   ✓ Configuration valid

📋 Found 2 enabled test case(s):
   0. Disable Virtual Service Test
   1. Enable Virtual Service Test

█████████████████████████████████████████████████████████████████████████████
🚀 STARTING PARALLEL TEST EXECUTION
   Test Cases: 2
   Max Workers: 4
█████████████████████████████████████████████████████████████████████████████

...

█████████████████████████████████████████████████████████████████████████████
📊 TEST EXECUTION SUMMARY
█████████████████████████████████████████████████████████████████████████████

   Total Tests: 2
   ✅ Passed: 2
   ❌ Failed: 0
   ⏱️ Total Duration: 3.45s

🎉 ALL TESTS PASSED!
█████████████████████████████████████████████████████████████████████████████
```

## Extending the Framework

### Adding New Stages

1. Create a new stage class in `src/stages.py`
2. Implement the `execute()` method returning a `StageResult`
3. Add the stage to the test executor workflow

### Adding New API Endpoints

1. Add endpoint path to `config/config.yaml`
2. Implement corresponding method in `src/api_client.py`

### Custom Mock Connections

1. Extend `MockSSHConnection` or `MockRDPConnection` in `src/mock_connections.py`
2. Add custom validation or simulation logic

## Troubleshooting

### Configuration Not Found
```
❌ Configuration Error: [Errno 2] No such file or directory
```
Ensure `config/config.yaml` and `config/test_cases.yaml` exist.

### Authentication Failed
```
❌ Login failed: Unauthorized
```
Verify credentials in `config/config.yaml` and ensure the API server is accessible.

### Virtual Service Not Found
```
❌ Virtual Service 'backend-vs-t1r_1000-1' not found
```
Check that the target virtual service exists in your sandbox environment.

## License

This project is provided for educational and demonstration purposes.
