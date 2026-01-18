.PHONY: test tests

NEO4J_VERSION?=5.26.19


rst-lint:
	uv run rst-lint README.rst
	uv run rst-lint CHANGELOG.rst

flake8:
	uv run flake8 neo4j_filters test

test: flake8
	uv run pytest test $(ARGS)

tests: test

coverage: flake8 rst-lint
	uv run coverage run --source neo4j_filters -m pytest test $(ARGS)
	uv run coverage report --show-missing --fail-under 100


# Docker test containers

container:
	docker run -d --rm --name neo4j-filters -p 7474:7474 -p 7687:7687 \
		-e NEO4J_AUTH=none \
		neo4j:$(NEO4J_VERSION)
