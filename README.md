Проєкт демонструє:
асинхронний FastAPI + SQLAlchemy 2.0
роботу з підписками та кредитами
atomic операції, історію транзакцій
internal / public / admin API

Для актуального .env:
INTERNAL_SERVICE_TOKEN=dev-internal-token-123456
X-Admin-Token: dev-admin-token-123456

🚀 Швидкий запуск (Windows)
1. Відкриття проєкту
cd webapp

2. Віртуальне середовище
python -m venv venv
venv\Scripts\activate

3. Встановлення залежностей
pip install -r requirements.txt

4. Запуск PostgreSQL та Redis
docker-compose up -d

5. Міграції бази даних
alembic revision --autogenerate -m "Initial migration"
alembic upgrade head

6. Заповнення БД тестовими даними
python scripts/seed_data.py


seed_data.py:

створює тарифні плани (Basic / Standard / Premium)
створює тестових користувачів
нараховує початкові кредити

7. Запуск API
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
API: http://localhost:8000
Swagger: http://localhost:8000/docs

🧪 Тестування
Автоматичні тести API
python scripts/test_api.py (При виконані оновлення підписки коритувача, може показати, що підписка з premium змінилася на premium. Це не помилка, просто підписка значе вже була premium )


test_api.py:

автоматично перевіряє більшість internal та public API
не перевіряє admin API

Admin API
перевіряється вручну через Swagger
http://localhost:8000/docs

потребує заголовка:
X-Admin-Token: dev-admin-token-123456

📂 Структура проєкту
webapp/
├── app/
│   ├── api/
│   │   ├── internal/      # Internal API (мікросервіси)
│   │   ├── public/        # Public API (frontend)
│   │   └── admin/         # Admin API
│   ├── core/              # config, security, redis
│   ├── models/            # SQLAlchemy models
│   ├── schemas/           # Pydantic schemas
│   ├── services/          # Бізнес-логіка
│   └── main.py
├── scripts/
│   ├── seed_data.py       # Заповнення БД
│   └── test_api.py        # Автоматичні API тести
├── migrations/            # Alembic міграції
├── docker-compose.yml
├── requirements.txt
├── .env
└── README.md