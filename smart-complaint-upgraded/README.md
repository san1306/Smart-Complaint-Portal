# Smart Complaint Portal - Upgraded (Flask)

Features added:
- User signup / login (session-based)
- Complaint submission with category + priority detection
- Department routing via email (SMTP)
- Two automated email triggers:
  1) After submission: email to department + confirmation to user
  2) On resolution: user receives "Resolved" email
- Admin dashboard with analytics (complaints per category, avg resolution time)

Quick Start:
1. Unzip and open project folder.
2. Create venv and activate it.
   python -m venv venv
   venv\Scripts\activate.bat   (Windows cmd) OR use PowerShell with Activate.ps1 after setting execution policy
3. Install requirements:
   pip install -r requirements.txt
4. Copy .env.example to .env and edit values (especially SMTP settings and ADMIN_USER/PASS)
   - If using Gmail with 2FA, generate an App Password for SMTP.
5. Initialize DB and default departments:
   python create_db.py
6. Run:
   python run.py
7. Open http://127.0.0.1:5000/

Default admin user you can use in the /admin login page is defined by .env (ADMIN_USER/ADMIN_PASS)
