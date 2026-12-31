# Integrated Client-Consultant Interaction Management System

A web application developed for **ORBIT Engineering Solutions** to manage devices, support tickets and consultant responses between clients and consultants.

## Features

- Separate client and consultant portals
- Client account management by consultants
- Device registry and support tickets with status tracking
- Consultant responses, with optional video links
- Device location map (MapLibre) and installation / connectivity statistics

## Stack

Angular 17 · FastAPI · MongoDB

## Security

- Passwords hashed with Argon2id
- Token-based authentication (JWT, 8-hour expiry)
- Role checks on the server: clients only reach their own data
- CORS limited to the configured frontend origin

## Run

Requirements: Node.js 18+, Python 3.10+, MongoDB on `localhost:27017`.

Backend:

```bash
cd fastapi-backend
pip install -r requirements.txt
python manage.py create-consultant consultant@example.com
uvicorn main:app --reload
```

If your database was created with an earlier version, run `python manage.py migrate-passwords` once.

Frontend (put your MapTiler key in `src/environments/environment.ts` first):

```bash
npm install
npx ng serve
```

Then open `http://localhost:4200/client` or `http://localhost:4200/consultant`.

### Backend settings

| Variable | Default |
| --- | --- |
| `MONGO_URL` | `mongodb://localhost:27017/` |
| `ALLOWED_ORIGINS` | `http://localhost:4200` |
| `JWT_SECRET` | random at each start |

## Screenshots

<img width="1919" alt="Screenshot 1" src="https://github.com/user-attachments/assets/ef447b71-89f6-43c4-bd3f-6cf1f4bab2bb" />
<img width="1919" alt="Screenshot 2" src="https://github.com/user-attachments/assets/23b8b444-e4e9-4916-b242-e5fae3432b3b" />
<img width="1914" alt="Screenshot 3" src="https://github.com/user-attachments/assets/2b733ffc-c719-4e96-9dda-b898c1303813" />
<img width="1919" alt="Screenshot 4" src="https://github.com/user-attachments/assets/9d6ff792-6ba7-40f2-a676-311e8bc8d931" />
<img width="1897" alt="Screenshot 5" src="https://github.com/user-attachments/assets/c23072ea-f4c4-4dde-81d8-271f442d1434" />
