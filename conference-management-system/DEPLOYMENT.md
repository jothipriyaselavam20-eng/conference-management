# Vercel deployment checklist

- [ ] Push the project root (the folder containing `vercel.json`) to GitHub.
- [ ] Create a hosted PostgreSQL database.
- [ ] Add `DATABASE_URL` in Vercel. Use a PostgreSQL URL; the app normalises common URL schemes.
- [ ] Add a strong `SECRET_KEY`.
- [ ] Add `ADMIN_EMAIL` and `ADMIN_PASSWORD`.
- [ ] Deploy from Vercel.
- [ ] Sign in with the admin account and create judge accounts.
- [ ] Test participant registration, PDF upload, admin verification, judge review and result publication.

Do not deploy with SQLite for real usage. Vercel serverless filesystems are ephemeral.
