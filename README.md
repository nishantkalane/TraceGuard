# TraceGuard

TraceGuard is a Flask learning project for product-batch traceability and recall
management. It demonstrates how manufacturers, distributors, retailers and
customers can share batch status and respond to a product safety notice.

The included water-product records are demonstration data, not live product
safety information. This repository does not create or configure AWS resources.

## Features

- Four responsive role-based portals with shared navigation and a server
  identification footer.
- Manufacturer batch creation, batch register and recall issuance.
- Distributor stock view, retailer transfer recording and recall acknowledgement.
- Retailer stock view, batch lookup and recall acknowledgement.
- Customer batch verification with manufacturer, product, dates and recall status.
- JSON APIs for batches, recalls, inventory, transfers and acknowledgements.
- `/health` and `/whoami` endpoints for later load-balancer diagnostics.
- Local JSON persistence with sample data, or optional private S3 JSON storage.

## Architecture

Flask routes are separated into page, diagnostic and API blueprints.
`services/traceability.py` contains validation and traceability operations, while
`services/data_store.py` loads and saves the shared data document. The storage
backend is selected with `STORAGE_BACKEND`:

- `local` is the default and stores JSON at `DATA_FILE`. It requires no AWS
  credentials. The file is created from sample data the first time it is read.
- `s3` reads and writes `S3_DATA_KEY` in `S3_BUCKET_NAME`, using the standard
  Boto3 credential chain (an EC2 instance profile is suitable when deployed).
  No object ACL is set and the bucket should remain private.

The S3 backend intentionally stores a small demo dataset in one JSON object. A
read-modify-write operation is not transactional, so concurrent updates can
overwrite one another. It is suitable for demonstrating shared data across
instances, but not a high-concurrency production inventory system.

## Directory structure

```text
TraceGuard/
├── routes/
│   ├── api.py
│   ├── main.py
│   └── portals.py
├── services/
│   ├── data_store.py
│   ├── s3_service.py
│   └── traceability.py
├── static/
│   ├── css/style.css
│   └── js/app.js
├── templates/
│   ├── base.html
│   ├── index.html
│   └── portal.html
├── tests/
│   ├── test_app.py
│   └── test_s3_service.py
├── app.py
├── config.py
├── test_config.py
├── test_s3_connection.py
├── requirements.txt
└── .env.example
```

## Technology

- Python 3.9+
- Flask and Jinja2
- HTML, CSS and browser JavaScript
- Boto3 for the optional S3 storage mode
- `python-dotenv` for local `.env` configuration

## Local setup

From PowerShell in the project directory:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python app.py
```

Open `http://127.0.0.1:5000`. The development server binds to `0.0.0.0` and
uses the `PORT` environment variable (default `5000`). Debug mode is off unless
`FLASK_DEBUG=true` is explicitly set. Keep `.env` private; it is ignored by Git.

## Environment variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `APP_NAME` | `TraceGuard` | Application name in diagnostics |
| `PORT` | `5000` | Development server listen port |
| `FLASK_DEBUG` | `false` | Enables Flask debug mode only when set to `true` |
| `SECRET_KEY` | local-only fallback | Flask session signing; set a unique value outside local development |
| `LOG_LEVEL` | `INFO` | Python application logging level |
| `INSTANCE_LABEL` | empty | Optional label returned by `/whoami` |
| `STORAGE_BACKEND` | `local` | `local` or `s3` |
| `DATA_FILE` | `instance/traceguard-data.json` | Local JSON data file |
| `AWS_REGION` | `ap-southeast-2` | Region for the S3 client |
| `S3_BUCKET_NAME` | empty | Private bucket used when storage is `s3` |
| `S3_DATA_KEY` | `traceguard/data.json` | JSON object key in the bucket |

For S3 mode, set `STORAGE_BACKEND=s3`, provide the bucket and region, and use
standard AWS credentials (for example, an EC2 instance profile). Do not put AWS
access keys in `.env`, source code or this repository. S3 requests are made only
when the S3 backend is selected.

## Application routes

| Method | Route | Description |
| --- | --- | --- |
| `GET` | `/` | Homepage and portal navigation |
| `GET` | `/portal/manufacturer` | Batch management and recall dashboard |
| `GET` | `/portal/distributor` | Inventory, transfers and recall dashboard |
| `GET` | `/portal/retailer` | Inventory, verification and recall dashboard |
| `GET` | `/portal/customer?batch_id=...` | Public batch verification |
| `GET` | `/health` | Lightweight application health response |
| `GET` | `/whoami` | Application, hostname and instance identification |
| `GET`, `POST` | `/api/batches` | List or create batches |
| `GET` | `/api/batches/<batch_id>` | Verify a batch and its active recall |
| `GET`, `POST` | `/api/recalls` | List or create recall notices |
| `GET` | `/api/inventory?role=...` | List inventory; role may be `distributor` or `retailer` |
| `POST` | `/api/transfers` | Transfer distributor stock to a retailer |
| `POST` | `/api/recalls/<recall_id>/acknowledge` | Record an organization acknowledgement |

JSON API validation errors include an `error` message and an appropriate 4xx
status code. Unknown batches and recalls return 404; duplicate or disallowed
operations return conflict or authorization-style 4xx responses.

### Health and instance identity

`GET /health` returns a small JSON response with HTTP 200 without accessing the
data store or AWS. It can be used as an Application Load Balancer health-check
path.

`GET /whoami` returns the application name, hostname, instance label and
instance ID. The instance ID is requested with an IMDSv2 token and short
timeouts; unavailable metadata falls back to `local`. The page footer reads this
endpoint so repeated requests can be used to observe which server responded.

## Tests

Run the test suite without AWS resources:

```powershell
python -m unittest discover -v
```

The S3 unit tests use mocks. `test_s3_connection.py` is an optional manual
connectivity check and is not part of test discovery; running it directly makes
a real S3 request and requires AWS credentials and a configured bucket.

## S3 integration

`services/s3_service.py` provides JSON read/write helpers and creates its Boto3
client only on the first S3 operation. S3 errors other than a missing object
propagate to Flask's error handling instead of being silently ignored. The app
does not set an ACL or make S3 objects public. For an EC2 deployment, attach an
IAM role with the minimum required object permissions for the configured
bucket/key.

## Future AWS deployment

This application does not provision infrastructure. A future manual deployment
can run the Flask application on two or more EC2 instances behind an
Application Load Balancer, use `/health` for target health checks, and configure
`STORAGE_BACKEND=s3` so instances read the same private S3 JSON object. Configure
the instance role, network access, bucket policy, target group and load balancer
separately. The JSON storage concurrency limitation above should be considered
before using this demo for real inventory operations.
