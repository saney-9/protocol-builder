"""Neo4j database connection manager."""

from contextlib import contextmanager
from typing import Generator

from loguru import logger
from neo4j import GraphDatabase, Driver, Session

from app.config import settings


class Neo4jConnection:
    """Manages Neo4j driver lifecycle and session creation."""

    _driver: Driver | None = None

    @classmethod
    def get_driver(cls) -> Driver:
        if cls._driver is None:
            cls._driver = GraphDatabase.driver(
                settings.neo4j_uri,
                auth=(settings.neo4j_user, settings.neo4j_password),
            )
            logger.info(f"Neo4j driver created for {settings.neo4j_uri}")
        return cls._driver

    @classmethod
    def close(cls) -> None:
        if cls._driver is not None:
            cls._driver.close()
            cls._driver = None
            logger.info("Neo4j driver closed")

    @classmethod
    def verify_connectivity(cls) -> bool:
        try:
            driver = cls.get_driver()
            driver.verify_connectivity()
            logger.info("Neo4j connectivity verified")
            return True
        except Exception as e:
            logger.error(f"Neo4j connectivity check failed: {e}")
            return False

    @classmethod
    @contextmanager
    def get_session(cls, database: str = "neo4j") -> Generator[Session, None, None]:
        driver = cls.get_driver()
        session = driver.session(database=database)
        try:
            yield session
        finally:
            session.close()


def init_database() -> None:
    """Initialize database with constraints and indexes for the USDM graph model."""
    constraints = [
        "CREATE CONSTRAINT study_id IF NOT EXISTS FOR (s:Study) REQUIRE s.id IS UNIQUE",
        "CREATE CONSTRAINT study_protocol_id IF NOT EXISTS FOR (s:Study) REQUIRE s.protocol_id IS UNIQUE",
        "CREATE CONSTRAINT objective_id IF NOT EXISTS FOR (o:StudyObjective) REQUIRE o.id IS UNIQUE",
        "CREATE CONSTRAINT endpoint_id IF NOT EXISTS FOR (e:StudyEndpoint) REQUIRE e.id IS UNIQUE",
        "CREATE CONSTRAINT population_id IF NOT EXISTS FOR (p:StudyPopulation) REQUIRE p.id IS UNIQUE",
        "CREATE CONSTRAINT criterion_id IF NOT EXISTS FOR (c:EligibilityCriterion) REQUIRE c.id IS UNIQUE",
        "CREATE CONSTRAINT intervention_id IF NOT EXISTS FOR (i:StudyIntervention) REQUIRE i.id IS UNIQUE",
        "CREATE CONSTRAINT arm_id IF NOT EXISTS FOR (a:StudyArm) REQUIRE a.id IS UNIQUE",
        "CREATE CONSTRAINT design_id IF NOT EXISTS FOR (d:StudyDesign) REQUIRE d.id IS UNIQUE",
        "CREATE CONSTRAINT epoch_id IF NOT EXISTS FOR (e:StudyEpoch) REQUIRE e.id IS UNIQUE",
        "CREATE CONSTRAINT encounter_id IF NOT EXISTS FOR (e:Encounter) REQUIRE e.id IS UNIQUE",
        "CREATE CONSTRAINT activity_id IF NOT EXISTS FOR (a:Activity) REQUIRE a.id IS UNIQUE",
        "CREATE CONSTRAINT cell_id IF NOT EXISTS FOR (c:StudyCell) REQUIRE c.id IS UNIQUE",
        "CREATE CONSTRAINT version_id IF NOT EXISTS FOR (v:StudyProtocolVersion) REQUIRE v.id IS UNIQUE",
        "CREATE CONSTRAINT user_id IF NOT EXISTS FOR (u:User) REQUIRE u.id IS UNIQUE",
        "CREATE CONSTRAINT user_email IF NOT EXISTS FOR (u:User) REQUIRE u.email IS UNIQUE",
        "CREATE CONSTRAINT review_id IF NOT EXISTS FOR (r:Review) REQUIRE r.id IS UNIQUE",
    ]

    with Neo4jConnection.get_session() as session:
        for constraint in constraints:
            try:
                session.run(constraint)
            except Exception as e:
                logger.warning(f"Constraint may already exist: {e}")
        logger.info("Database schema initialized")
