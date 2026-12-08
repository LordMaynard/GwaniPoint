# GWANI POINT

**A digital marketplace connecting customers with skilled service professionals in Nigeria.**

GWANI POINT is a full-stack services marketplace designed to help customers discover, explore, and book professionals for everyday home, technical, and business-related services.

The platform is being developed with an initial focus on Port Harcourt, Rivers State, Nigeria.

## The Problem

Finding reliable professionals for essential services can be difficult. Customers often depend on informal referrals, while skilled professionals lack a structured digital platform to showcase their services and reach more customers.

GWANI POINT aims to bridge this gap through a centralised digital marketplace.

## Core Features

### Customer Experience
- Browse service categories and individual services.
- Search and explore available services.
- View detailed service information.
- Register and authenticate customer accounts.
- Discover service professionals.
- Create and manage service bookings.

### Service Professional Experience
- Professional account management.
- Service listing and management.
- Booking management.
- Booking acceptance and rejection.
- Service progress updates.

### Payments and Administration
- Flutterwave payment gateway integration.
- Nigerian naira (NGN) payment support.
- Platform commission calculation.
- Administrator-controlled provider payouts.
- Booking cancellation and refund management.

> **Development status:** The backend APIs and frontend are being developed progressively. Not every feature listed above is fully connected to the user interface yet.

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React |
| Programming Language | TypeScript |
| Frontend Tooling | Vite |
| Backend | Python, Django |
| API | Django REST Framework |
| Database | PostgreSQL |
| Payments | Flutterwave |
| Version Control | Git and GitHub |

## Project Structure

```
GWANI-POINT/
├── backend/
│   ├── accounts/
│   ├── bookings/
│   ├── catalog/
│   ├── config/
│   ├── payments/
│   ├── providers/
│   └── manage.py
│
├── frontend/
│   ├── public/
│   └── src/
│       ├── assets/
│       ├── components/
│       ├── hooks/
│       ├── layouts/
│       ├── pages/
│       ├── services/
│       └── types/
│
├── docs/
├── infrastructure/
├── scripts/
└── README.md
```

## Getting Started

### Prerequisites

You will need:

- Python
- Node.js and npm
- PostgreSQL
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/LordMaynard/GwaniPoint.git
cd GwaniPoint
```

### 2. Set Up the Backend

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a local `.env` file using `.env.example` as a reference.

Configure your Django secret key, PostgreSQL credentials, and other required environment variables.

Run database migrations:

```bash
python manage.py migrate
```

Start the Django development server:

```bash
python manage.py runserver
```

Backend address:

`http://127.0.0.1:8000/`

### 3. Set Up the Frontend

Open another terminal and navigate to the frontend:

```bash
cd frontend
npm install
npm run dev
```

Vite will display the local frontend address in your terminal.

### 4. Build the Frontend

```bash
npm run build
```

## API Overview

The backend exposes REST API endpoints for:

| Endpoint | Purpose |
|---|---|
| `/api/auth/` | User authentication |
| `/api/catalog/` | Service categories and catalogue |
| `/api/providers/` | Service professionals |
| `/api/bookings/` | Booking management |
| `/api/payments/` | Payment operations |

## Business Model

GWANI POINT follows a commission-based marketplace model.

- Default platform commission: 10% of the total service amount.
- Customers pay the payment-processing fee.
- Customers pay the full agreed service amount before work begins.
- Provider payouts are administered by the platform.

## Development Roadmap

GWANI POINT is under active development.

Current development priorities include:

- Completing customer and professional dashboards.
- Connecting end-to-end booking workflows.
- Completing payment workflows.
- Expanding automated tests.
- Improving security and performance.
- Preparing deployment infrastructure.

## Author

**LordMaynard**

GitHub: [@LordMaynard](https://github.com/LordMaynard)

---

*GWANI POINT — Connecting people with the professionals they need.*