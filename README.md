# ResolveIQ – Complaint & Service Request Management System

**An individually developed full-stack web application designed for transparent, systematic complaint tracking, resolution verification, and incident intelligence.**

Built with **Django 5.x** (Backend authority, Session Auth, ORM, SQLite) and **React 19 + Vite** (Editorial administrative UI, Swiss typographic design system, Recharts data visualization).

---

## 1. Project Introduction & Problem Statement

In academic institutions and enterprise operations, service complaints and maintenance requests are often submitted through scattered, informal communication channels (emails, chat groups, verbal notices). Consequently:
- Requests fall through the cracks or languish without accountability.
- Requesters lack visibility into what stage their request is in.
- Multiple complaints regarding the same core failure (e.g. widespread Wi-Fi failure or power loss) are logged redundantly without shared context.
- When an issue is claimed to be resolved, there is no formal verification loop allowing users to verify if the problem is actually resolved or if it persists and needs reopening.
- Organizations fail to capture root causes and institutional knowledge to prevent repeated issues.

**ResolveIQ** is engineered to resolve these operational bottlenecks through a centralized, transparent platform with clear SLA deadline enforcement, rule-based incident grouping, and two-sided resolution verification.

---

## 2. Key Objectives & Scope

- **For Regular Users:**
  - Submit requests with structured categories, locations, severities, and optional file attachments.
  - Track full chronological activity timelines with immutable audit records.
  - Two-step resolution verification: Confirm resolution (closes ticket) or reject with reason (reopens ticket).
  - Submit 1–5 star satisfaction feedback with qualitative feedback.
  - Cancel eligible unreviewed/submitted requests.
  - Access published Knowledge Base troubleshooting procedures before submitting requests.

- **For Administrators & Maintenance Staff:**
  - Complete operations dashboard with real-time database KPIs and trend charts.
  - Triage, assign responsible staff, override priorities with mandatory justifications.
  - Enforce status transitions: `Submitted` → `Under Review` → `Assigned` → `In Progress` → `Resolved` → `Closed` / `Reopened`.
  - **Incident Intelligence:** Group multiple related complaints into a single operational incident with root cause and preventive action tracking. Rule-based suggestions detect related complaints by category and location overlap.
  - **Knowledge Base Management:** Publish verified resolution steps and preventive recommendations directly from resolved complaints.
  - **System Administration:** Manage issue categories, default priorities, and promote/assign user roles (`user`, `staff`, `admin`).

---

## 3. Technology Stack & Architectural Decisions

### Backend
- **Python 3.13 / Django 5.1**
- **Django ORM** with SQLite database.
- **Django Built-in Session Authentication** with HTTP-only cookies and SameSite CSRF protection (`X-CSRFToken` header flow).
- **Pure Django Views with `JsonResponse`**: Intentionally designed without DRF (Django REST Framework) to demonstrate deep understanding of Django core internals, request validation, database transactions (`transaction.atomic`), and custom RESTful design.
- **Django Admin**: Custom admin integration with inline activity history and SLA indicators.

### Frontend
- **React 19** with **Vite**.
- **React Router 7**: Protected routes with role-based access control (`ProtectedRoute`, `GuestRoute`).
- **Design System**: Editorial Swiss typography using DM Sans and DM Serif Display, restrained warm palette (`#F5F4EF` canvas, `#FFFFFF` cards, `#A34F36` terracotta accent, `#65745C` olive secondary), precise 4px/8px spacing grid, and no generic gradients or glassmorphism.
- **Lucide React Icons** & **Recharts**: Clean, restrained data visualizations.
- **Proxy Communication**: Vite development server proxies `/api` and `/media` directly to `http://127.0.0.1:8000`.

---

## 4. Database Architecture & Model Relationships

The database schema is organized into 5 decoupled Django applications:

```
+--------------------------------------------------------------------------+
|                                User (Django Auth)                        |
|   id, username, email, first_name, last_name, is_staff, is_superuser     |
+--------------------------------------------------------------------------+
       | 1:1                                        | 1:N (owner/assignee)
+-------------------+                        +-------------------------------+
|    UserProfile    |                        |          Complaint            |
| role (user/staff/ |                        | reference_number (REQ-YYYY-X) |
| admin), department|                        | title, description, location  |
| phone             |                        | severity, priority, status    |
+-------------------+                        | sla_deadline, is_overdue      |
                                             | root_cause, resolution_notes  |
       +-----------------------------------> | resolution_verified           |
       | 1:N (Category)                      | supporting_image, attachment  |
+-------------------+                        +-------------------------------+
|     Category      |                                | 1:N             | 1:1
| name, slug, icon  |               +----------------+          +------------+
| default_priority  |               |                           |  Feedback  |
| is_active         |     +-------------------+                 | rating 1-5 |
+-------------------+     | ComplaintActivity |                 | comments   |
       | 1:N              | action, description                 +------------+
       |                  | actor, timestamp  |
+-------------------+     +-------------------+
|     Incident      |
| incident_number   | <----------------------+ (optional foreign key)
| title, location   |                        |
| severity, status  |                        |
| root_cause, action|                        |
+-------------------+                        |
                                    +-------------------+
+-------------------+               |   Notification    |
| KnowledgeArticle  |               | user, title, msg  |
| title, problem    |               | is_read, type     |
| root_cause, steps |               +-------------------+
| author, views     |
+-------------------+
```

### SLA Calculation Policy
- **Critical:** 4 hours resolution window.
- **High:** 12 hours resolution window.
- **Medium:** 24 hours resolution window.
- **Low:** 72 hours resolution window.

Priority is automatically calculated using the highest severity between user input and category default, while allowing administrative overrides with mandatory justification.

---

## 5. Directory Structure

```
ResolveIQ/
│
├── backend/
│   ├── config/              # Root URL routing, WSGI, settings
│   ├── accounts/            # User profile, session auth, CSRF, permissions
│   ├── complaints/          # Complaint CRUD, categories, SLA, activities, feedback
│   │   └── management/
│   │       └── commands/    # seed_demo.py command
│   ├── incidents/           # Incident grouping, candidate suggestion algorithms
│   ├── knowledge/           # Knowledge base articles, search, view counters
│   ├── notifications/       # In-app notifications, resolution verify, analytics
│   ├── manage.py
│   ├── requirements.txt
│   └── db.sqlite3
│
├── frontend/
│   ├── src/
│   │   ├── components/      # AppShell, ProtectedRoute
│   │   ├── context/         # AuthContext, ToastContext
│   │   ├── pages/           # All application pages (User & Admin)
│   │   ├── services/        # Centralized api.js client
│   │   ├── styles/          # global.css design system
│   │   ├── App.jsx          # Route declarations
│   │   └── main.jsx         # Entry point with BrowserRouter
│   ├── package.json
│   └── vite.config.js       # Vite dev proxy configuration
│
└── README.md
```

---

## 6. Installation & Setup Instructions

### Prerequisites
- Python 3.10+ (tested on Python 3.13)
- Node.js 18+ (tested on Node v24)
- npm 9+

### Backend Setup
1. Open a terminal in the project directory:
   ```bash
   cd e:\Projects\ResolveIQ\backend
   ```
2. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run database migrations:
   ```bash
   python manage.py migrate
   ```
4. Populate demo data:
   ```bash
   python manage.py seed_demo
   ```
   *(To reset and repopulate cleanly at any time, run `python manage.py seed_demo --reset`)*

### Frontend Setup
1. In another terminal:
   ```bash
   cd e:\Projects\ResolveIQ\frontend
   ```
2. Install npm dependencies:
   ```bash
   npm install
   ```

---

## 7. How to Run the Application

### 1. Start the Django Backend Server
```bash
cd e:\Projects\ResolveIQ\backend
python manage.py runserver
```
*Django runs on `http://127.0.0.1:8000`.*
*Django Admin is accessible at `http://127.0.0.1:8000/admin/`.*

### 2. Start the React Frontend Dev Server
```bash
cd e:\Projects\ResolveIQ\frontend
npm run dev
```
*Frontend runs on `http://localhost:5173`.*

Open your web browser and navigate to **`http://localhost:5173`**.

---

## 8. Demonstration Credentials

All accounts come pre-populated via the `seed_demo` command:

| Role | Username | Password | Purpose |
|------|----------|----------|---------|
| **Administrator (Dinesh Reddy)** | `dinesh.reddy` | `Admin@1234` | Full operational control, analytics, triage, incident linking, category management |
| **Regular User (Manpreet Singh Sidhu)** | `manpreet.sidhu` | `User@1234` | Submit complaints, view personal requests, verify resolution, submit feedback |
| **Responsible Staff (Yogansh Mahajan)** | `yogansh.mahajan` | `Staff@1234` | Maintenance staff assigned to service requests |
| **Student User (Ayush Gaur)** | `ayush.gaur` | `User@1234` | Department user submitting infrastructure requests |
| **Student User (Harshit Aggarwal)** | `harshit.aggarwal` | `User@1234` | Department user submitting maintenance requests |

---

## 9. Key API Endpoints

### Authentication (`/api/auth/`)
- `GET /api/auth/csrf/` – Fetch CSRF token and set session cookie.
- `POST /api/auth/login/` – Authenticate user session.
- `POST /api/auth/logout/` – Destroy user session.
- `POST /api/auth/register/` – Register standard user.
- `GET /api/auth/me/` – Current session user data.
- `POST /api/auth/profile/` – Update profile details.
- `GET /api/auth/users/` – Staff/user listing (Admin/Staff only).

### Complaints (`/api/complaints/`)
- `GET /api/complaints/` – Filtered list (Users see own tickets; Admins see all).
- `POST /api/complaints/` – Submit complaint (supports multipart file uploads).
- `GET /api/complaints/<ref_or_id>/` – Detail view with full activity history.
- `POST /api/complaints/<ref_or_id>/status/` – Update status with transition rules.
- `POST /api/complaints/<ref_or_id>/assign/` – Assign responsible staff.
- `POST /api/complaints/<ref_or_id>/priority/` – Administrative priority override.
- `POST /api/complaints/<ref_or_id>/cancel/` – Owner cancel request.
- `GET /api/complaints/<ref_or_id>/related/` – Rule-based related ticket detection.

### Incidents (`/api/incidents/`)
- `GET /api/incidents/` – List operational incidents.
- `POST /api/incidents/` – Declare new incident (Admin only).
- `GET /api/incidents/<id>/` – Incident detail with all grouped complaints.
- `POST /api/incidents/<id>/link/` – Link/unlink complaint to incident.
- `GET /api/incidents/<id>/suggest/` – Suggest candidate complaints for grouping.

### Knowledge Base (`/api/knowledge/`)
- `GET /api/knowledge/` – List published articles.
- `GET /api/knowledge/<id>/` – Read article and increment view counter.
- `POST /api/knowledge/` – Publish article (Admin only).
- `GET /api/knowledge/suggest/?q=...` – Suggest troubleshooting articles during submission.

### Notifications & Verification (`/api/notifications/`)
- `GET /api/notifications/` – In-app alerts for status changes and SLA warnings.
- `POST /api/notifications/verify/<ref>/` – User verification loop (`confirm` or `reject` + reason).
- `POST /api/notifications/feedback/<ref>/` – Rate closed complaint (1–5 stars).
- `GET /api/notifications/analytics/` – Administrative analytics KPIs and breakdown.
- `GET /api/notifications/dashboard/` – Personalized user dashboard stats.

---

## 10. Automated Testing

ResolveIQ includes comprehensive Django automated test suites covering authentication, object-level authorization, status transitions, SLA calculations, incident linking, knowledge base suggestions, and resolution verification:

```bash
cd e:\Projects\ResolveIQ\backend
python manage.py test
```

Expected result:
```
Ran 7 tests in ~23s
OK
```

To build the React production bundle:
```bash
cd e:\Projects\ResolveIQ\frontend
npm run build
```

---

## 11. Academic Viva & Defense Guide

When presenting this project for an academic defense:

1. **Why not Django REST Framework?**
   Demonstrates mastery of Django's fundamental HTTP lifecycle: handling request streams, parsing JSON and multipart boundaries, setting secure cookies, and applying object-level permissions manually without framework bloat.
2. **How is SLA calculated?**
   Explain that the complaint model computes the SLA deadline at submission time using timezone-aware datetimes (`timezone.now() + timedelta(...)`). The `is_overdue` property dynamically evaluates whether the deadline has passed while the ticket is active.
3. **What is Incident Intelligence?**
   Explain the difference between isolated ticketing and operational clustering: when 10 students complain about Wi-Fi in the library, an admin can group all 10 under one incident. Resolving the incident automatically updates all linked tickets and captures root cause and preventive actions.
4. **How does the Resolution Verification loop work?**
   Emphasize that tickets do not close when staff mark them resolved. The ticket enters `Resolved` status, notifying the user. Only when the requester confirms that the physical problem is fixed does it transition to `Closed`. If the user rejects the fix, the ticket automatically transitions to `Reopened` with user-provided rejection remarks.
