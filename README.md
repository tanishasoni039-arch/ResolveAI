# ResolveAI

A local Django workspace for campus complaints. Students can preview how their report will be routed, track it by ID and rate its resolution. Staff can triage reports, review likely duplicates, manage student access and export a filtered queue.

## Run in VS Code on Windows

1. Install Python 3.12 and open the extracted **ResolveAI** folder in VS Code. The Explorer should show `manage.py`.
2. Open **Terminal → New Terminal** and run the following PowerShell commands. Calling the virtual environment’s Python directly also works when PowerShell script activation is disabled.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py seed_demo
.\.venv\Scripts\python manage.py createsuperuser
.\.venv\Scripts\python manage.py runserver
```

If the Python launcher is unavailable, substitute `python` for `py -3.12`. Select **Python: Select Interpreter** in the VS Code command palette and choose the new environment. On macOS or Linux, create the environment with `python3.12 -m venv .venv` and use `.venv/bin/python` for the remaining commands.

3. Open [the local application](http://127.0.0.1:8000/). Sign in with the superuser you created for the campus-wide overview. Use **Create an account** in a separate browser profile for a student session.
4. The seed command creates 12 fictional complaints across several months for `demo.student`. To sign in as that student, set a password with `python manage.py changepassword demo.student` using the environment interpreter. Re-running the seed command skips existing samples.
5. Stop the server with Ctrl+C. SQLite saves reports between sessions. The first installation downloads dependencies. Subsequent analysis and charts run locally on CPU, including spaCy lookup tables, VADER’s lexicon and the bundled Chart.js library.

## Five-minute demonstration

- As a student, open **New complaint**. Enter “There is a burning smell coming from the electrical switchboard in the computer laboratory. It could cause a fire.” Select **Review analysis**. Inspect the category, department, keywords, sentiment score and critical priority. With sample data loaded, the preview also flags the matching report.
- Select **Submit complaint** and copy the assigned CMP number. IDs start at CMP-0001 on an empty database. Search for the number under **Complaints**.
- In the staff session, filter by **Critical** or **Possible duplicates**, open the report, change its department or priority and add resolution remarks. Set its status to **Resolved** and save. Original predictions remain visible alongside the current assignment.
- Return to the student detail page, refresh and rate the resolution. Compare the personal dashboard with the administrator’s campus totals. Export the filtered records from the staff complaint list.

## Architecture and schema

Django templates submit CSRF-protected forms to routes in `resolve/urls.py`. Authentication uses Django sessions, password hashing and built-in login, logout and registration forms. The views scope each complaint query to its owner unless the requester is staff. Students receive a percentage for a cross-user duplicate. Only staff can open the related report.

| Component | Responsibility |
|---|---|
| desk/accounts.py, forms.py | Registration, profile editing and validated form inputs |
| desk/views.py, services.py | Review, signed confirmation, routing, atomic persistence and history |
| desk/nlp.py | Normalization, analysis and sparse TF-IDF cosine similarity |
| desk/staff.py | Account activation and filtered CSV export |
| desk/analytics.py | Aggregate visible records for charts and department performance |
| desk/templates, desk/static/desk | Responsive templates, themes, sidebar and Chart.js |
| data/complaints.json, desk/management | Sample text and repeatable demonstration loader |
| desk/migrations | Versioned database schema and department seed |

| Table | Relationships and purpose |
|---|---|
| auth_user | Django user, profile fields, hashed password, active and staff flags |
| desk_department | Unique department name; referenced by many complaints |
| desk_complaint | Owner and department foreign keys, description, effective category, priority, status, remarks, created time; primary key formats the tracking ID |
| desk_analysis | One original analysis per complaint; sentiment and compound score, category, priority, keywords, tokens and optional foreign key to the closest earlier complaint |
| desk_history | Many timestamped events per complaint; actor, status and note |
| desk_feedback | One rating (1–5) and optional comment per resolved complaint |

## Explain the NLP in a viva

1. Normalize English text, standardize contractions, tokenize with NLTK and lemmatize with spaCy's English lookup table. Drop punctuation and stop words from classification features while retaining negation.
2. Count matching category dictionary phrases, weighting multiword phrases more heavily. Use Other when no rule matches. A category-to-department table routes the report.
3. Run VADER on the original text to retain capitalization, punctuation and negation. Scores range from −1 to +1. Scores at or below −0.05 are negative; at or above +0.05 are positive.
4. Check contextual hazard phrases first, then security, urgent wording and strong negative sentiment. Surface matched phrases, locations and frequent content words. The rules target English campus complaints and can miss paraphrases, sarcasm and complicated negation.
5. Fit smoothed inverse document frequencies to the new report and saved token lists. Multiply term counts by IDF, compute cosine similarity and warn when the best match reaches 65%. The user can continue after reviewing the warning. Comparing every earlier record suits a small demonstration dataset.
6. Compute dashboard metrics from the requesting user's visible rows. Resolution rate is resolved divided by total. Department performance shows resolved and total counts. Monthly volume groups submission timestamps by local calendar month.

## Verification

Run from the project directory with the virtual environment interpreter:

```powershell
.\.venv\Scripts\python manage.py check
.\.venv\Scripts\python manage.py test
```

Django creates an isolated test database. Tests cover the electrical example, hazard negation, similarity, confirmation, ownership, staff privileges, feedback, CSV filtering, authentication, validation, CSRF, sample loading and dashboard totals. Local settings default to loopback access and development mode. The first run creates a local session secret beside manage.py.

## Platform interface

The public home page includes a local NLP playground. Analysis previews do not create complaints. For signed-in visitors, playground similarity compares only accessible tickets. The submission form checks potential duplicates across the campus and conceals other students’ records. Use the profile menu for the personal dashboard and staff tools. The complaint directory supports date and department filters, grid/table views, pagination and staff detail panels. Analytics reports time to the first recorded resolution. Light, dark and system themes share local Inter typography and adapt the charts automatically.
