.PHONY: help up down logs logs-service logs-client logs-es test clean rebuild

help:
	@echo "Distributed Arithmetic Processing System"
	@echo ""
	@echo "Available commands:"
	@echo "  make up          - Build and start all services"
	@echo "  make down        - Stop and remove all services"
	@echo "  make logs        - View logs from all services"
	@echo "  make logs-service - View service logs"
	@echo "  make logs-client  - View client logs"
	@echo "  make logs-es     - View Elasticsearch logs"
	@echo "  make test        - Run unit tests"
	@echo "  make clean       - Clean up volumes and containers"
	@echo "  make rebuild     - Rebuild and restart services"
	@echo ""
	@echo "Services:"
	@echo "  - Service API:    http://localhost:8000"
	@echo "  - API Docs:       http://localhost:8000/docs"
	@echo "  - Elasticsearch:  http://localhost:9200"
	@echo "  - Kibana:         http://localhost:5601"

up:
	@echo "Building and starting services..."
	docker-compose up --build -d elasticsearch kibana service
	@echo "Waiting for services to be healthy..."
	@sleep 10
	@echo "Starting client..."
	docker-compose up client

down:
	@echo "Stopping all services..."
	docker-compose down

logs:
	docker-compose logs -f

logs-service:
	docker-compose logs -f service

logs-client:
	docker-compose logs -f client

logs-es:
	docker-compose logs -f elasticsearch

test:
	@echo "Running unit tests..."
	cd tests && python -m pytest -v

clean:
	@echo "Cleaning up..."
	docker-compose down -v
	@echo "Removing built images..."
	docker rmi distributed-calc-service distributed-calc-client 2>/dev/null || true

rebuild:
	@echo "Rebuilding services..."
	docker-compose down
	docker-compose build --no-cache
	docker-compose up -d elasticsearch kibana service
	@echo "Waiting for services..."
	@sleep 10
	docker-compose up client
