# Client–Consultant Management System

Web application connecting clients and consultants, developed for ORBIT Engineering Solutions.

- Separate client and consultant spaces
- Device registry with locations and a map
- Support tickets and consultant responses
- Device and ticket statistics

**Stack:** Angular 17, FastAPI, MongoDB

## Run
Requires MongoDB on `localhost:27017`.

```bash
cd fastapi-backend
pip install -r requirements.txt
python -m uvicorn main:app --port 8000 --reload

# second terminal, project root
npm install
npx ng serve
```

<img width="1919" height="860" alt="Image" src="https://github.com/user-attachments/assets/ef447b71-89f6-43c4-bd3f-6cf1f4bab2bb" />
<img width="1919" height="870" alt="Image" src="https://github.com/user-attachments/assets/23b8b444-e4e9-4916-b242-e5fae3432b3b" />
<img width="1914" height="859" alt="Image" src="https://github.com/user-attachments/assets/2b733ffc-c719-4e96-9dda-b898c1303813" />
<img width="1919" height="872" alt="Image" src="https://github.com/user-attachments/assets/9d6ff792-6ba7-40f2-a676-311e8bc8d931" />
<img width="1897" height="859" alt="Image" src="https://github.com/user-attachments/assets/c23072ea-f4c4-4dde-81d8-271f442d1434" />
