import pytest
from neo4j import GraphDatabase

NEO4J_URI = "NEO4J_URI"
NEO4J_USER = "NEO4J_USER"
NEO4J_PASSWORD = "NEO4J_PASSWORD"


def pytest_addoption(parser):
    parser.addoption(
        "--neo4j-uri",
        action="store",
        dest=NEO4J_URI,
        default="bolt://localhost:7687",
        help='Neo4j URI (e.g. "bolt://localhost:7687")',
    )
    parser.addoption(
        "--neo4j-user",
        action="store",
        dest=NEO4J_USER,
        default="neo4j",
        help="Neo4j username",
    )
    parser.addoption(
        "--neo4j-password",
        action="store",
        dest=NEO4J_PASSWORD,
        default="password",
        help="Neo4j password",
    )


@pytest.fixture(scope="session")
def neo4j_config(request):
    return {
        "uri": request.config.getoption(NEO4J_URI),
        "auth": (
            request.config.getoption(NEO4J_USER),
            request.config.getoption(NEO4J_PASSWORD),
        ),
    }


@pytest.fixture(scope="session")
def neo4j_driver(neo4j_config):
    driver = GraphDatabase.driver(neo4j_config["uri"], auth=neo4j_config["auth"])
    yield driver
    driver.close()


@pytest.fixture
def neo4j_session(neo4j_driver):
    with neo4j_driver.session() as session:
        # Start with a clean database
        session.run("MATCH (n) DETACH DELETE n")
        yield session
        # Clean up after test
        session.run("MATCH (n) DETACH DELETE n")


@pytest.fixture
def sample_data(neo4j_session):
    """
    Injects a small dataset into Neo4j for testing.
    Equivalent to the models in test/models.py
    """
    cypher = """
    CREATE (b1:Bar {id: 1, name: 'bar1', count: 100})
    CREATE (b2:Bar {id: 2, name: 'bar2', count: 200})

    CREATE (f1:Foo {id: 1, name: 'foo1', count: 10})
    CREATE (f2:Foo {id: 2, name: 'foo2', count: 20})
    CREATE (f3:Foo {id: 3, name: 'foo3', count: 30})

    CREATE (f1)-[:BELONGS_TO]->(b1)
    CREATE (f2)-[:BELONGS_TO]->(b1)
    CREATE (f3)-[:BELONGS_TO]->(b2)

    CREATE (z1:Baz {id: 1, name: 'baz1', count: 5})

    CREATE (q1:Qux {
        id: 1,
        name: 'qux1',
        count: 50,
        created_at: '2023-01-01',
        execution_time: '2023-01-01T12:00:00',
        expiration_time: '12:00:00'
    })

    CREATE (c1:Corge {id: 1, name: 'corge1', tags: ['tag1', 'tag2', 'shared']})
    CREATE (c2:Corge {id: 2, name: 'corge2', tags: ['tag3', 'shared']})
    """
    neo4j_session.run(cypher)
    return {
        "bars": [1, 2],
        "foos": [1, 2, 3],
        "bazs": [1],
        "quxs": [1],
        "corges": [1, 2],
    }
