# Conference Management System

A role-based conference paper submission and evaluation web application based on the OOSE mini-project proposal.

## Features

### Participant
- Register and log in.
- Maintain profile details.
- Submit a research paper as a PDF.
- Track verification and review status.
- View judge feedback, scores and published decisions.

### Admin
- Dashboard with submission statistics.
- Verify or reject participant and paper details.
- View/download submitted PDFs.
- Create judge accounts.
- Publish final decisions: Selected, Average, or Rejected.
- Review scores and feedback.

### Judge
- View papers verified by the admin.
- Review papers and provide a score (0–100) and feedback.
- Update their review until the result is published.

## Technology

- Python 3.11+
- Flask
- Flask-SQLAlchemy
- PostgreSQL (recommended for deployment)
- HTML, CSS and vanilla JavaScript
- Vercel Python Functions

## Run locally

1. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   # Windows
   .venv\Scripts\activate
   # macOS/Linux
   source .venv/bin/activate
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and configure values if needed.
   The application reads environment variables directly; for local use you can
   export them in your shell or install `python-dotenv` and load `.env`.

   The project includes `python-dotenv`, so values in `.env` are loaded automatically.\n\n4. Start the application:

   ```bash
   python run.py
   ```

5. Open http://127.0.0.1:5000

### Local demo admin

When `SEED_DEMO_ADMIN=1` and no admin exists:

- Email: `admin@conference.local`
- Password: `Admin@12345`

Change this password before using the application beyond local testing.

## Deploy to Vercel

**Important:** Vercel's filesystem is ephemeral. Do not use SQLite as the production database.
Use a hosted PostgreSQL database such as Neon.

1. Push this project to a GitHub repository.
2. Create a PostgreSQL database (Neon is one option).
3. In Vercel, import the GitHub repository.
4. Add these Environment Variables in Project Settings → Environment Variables:
   - `DATABASE_URL`: your PostgreSQL connection string. It can start with `postgresql://` or `postgres://`; both are normalised by the app.
   - `SECRET_KEY`: a long, random secret.
   - `ADMIN_EMAIL`: the email for your initial administrator.
   - `ADMIN_PASSWORD`: a strong initial administrator password.
5. Deploy.

The application creates its tables automatically when it starts. The first admin account is created from `ADMIN_EMAIL` and `ADMIN_PASSWORD` if it does not already exist.

After the first deployment, sign in as admin and create judge accounts from the Admin dashboard.

## Database and file storage

Uploaded PDFs are stored as binary data in PostgreSQL, not on the Vercel filesystem. This keeps paper files available across serverless invocations and redeployments. The application limits PDF uploads to 8 MB.

For a larger production conference, move paper files to object storage (for example, Vercel Blob or S3-compatible storage) and keep only file metadata in PostgreSQL.

## Roles and workflow

1. Participant registers and submits a PDF.
2. Admin verifies participant/paper details.
3. Verified papers become visible to judges.
4. Judges submit a score and written feedback.
5. Admin publishes a decision. The average judge score is shown alongside the decision.
6. Participant sees the published result in their dashboard.

A paper can be published as:
- **Selected**: strong paper / selected for the conference.
- **Average**: average entry / not selected for the top category.
- **Rejected**: rejected by the admin.

The admin makes the final decision; the average score is provided as supporting information.

## Security notes

- Passwords are hashed using Werkzeug.
- Role-based access control protects admin and judge routes.
- Flask-WTF CSRF protection is enabled for forms.
- Session cookies are HTTP-only and production cookies are marked secure.
- PDF uploads are restricted to PDF content and 8 MB.
- Set a strong `SECRET_KEY` and unique admin credentials before deployment.

## Project structure

```text
conference-management-system/
├── api/
│   └── index.py
├── cms/
│   ├── __init__.py
│   ├── models.py
│   ├── auth.py
│   ├── routes.py
│   ├── templates/
│   └── static/
├── .env.example
├── .gitignore
├── requirements.txt
├── run.py
└── vercel.json
```
