.PHONY: up down build logs migrate test seed seed-profile lint demo health

up:
	cp -n .env.example .env 2>/dev/null || true
	docker compose up --build -d

down:
	docker compose down

build:
	docker compose build

logs:
	docker compose logs -f

migrate:
	docker compose exec api alembic upgrade head

test:
	docker compose run --rm --entrypoint pytest api -v

seed:
	docker compose exec -T api python -m scripts.seed

seed-profile:
	docker compose --profile seed run --rm seed

demo: up
	@echo "Waiting for services to be healthy…"
	@sleep 15
	$(MAKE) seed

health:
	@curl -sf http://localhost:8000/health | head -c 200 && echo ""
	@curl -sf http://localhost:8000/ready | head -c 200 && echo ""

lint:
	cd backend && ruff check app tests 2>/dev/null || echo "Install ruff locally to run lint"
