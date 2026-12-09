
# data_processing/database.py

from sqlalchemy import (
    create_engine,
    Column,
    String,
    Float,
    Boolean,
    DateTime,
    BigInteger,
    ForeignKey,
    UniqueConstraint
)

from sqlalchemy.orm import (
    declarative_base,
    sessionmaker
)

from .models import AircraftObservation
from config import DATABASE_URL


Base = declarative_base()


class AircraftDB(Base):

    __tablename__ = "aircraft"

    icao24 = Column(String(6), primary_key=True)
    callsign = Column(String(20))
    origin_country = Column(String(100))


class ObservationDB(Base):

    __tablename__ = "observations"

    id = Column(BigInteger, primary_key=True, autoincrement=True)

    icao24 = Column(
        String(6),
        ForeignKey("aircraft.icao24"),
        nullable=False
    )

    observed_at = Column(DateTime(timezone=True), nullable=False)
    time_position = Column(DateTime(timezone=True))
    last_contact = Column(DateTime(timezone=True))

    latitude = Column(Float)
    longitude = Column(Float)

    altitude = Column(Float)
    velocity = Column(Float)
    true_track = Column(Float)
    vertical_rate = Column(Float)

    on_ground = Column(Boolean)

    __table_args__ = (
        UniqueConstraint(
            "icao24",
            "observed_at",
            name="uq_aircraft_observation_time"
        ),
    )


class DatabaseManager:

    def __init__(self, database_url=DATABASE_URL):

        self.engine = create_engine(
            database_url,
            pool_pre_ping=True
        )

        self.Session = sessionmaker(
            bind=self.engine,
            expire_on_commit=False
        )

    def create_tables(self):

        Base.metadata.create_all(self.engine)

    def save_observations(self, observations):

        session = self.Session()

        try:

            saved = 0

            for obs in observations:

                # Création ou mise à jour de l'aéronef
                aircraft = session.get(
                    AircraftDB,
                    obs.icao24
                )

                if aircraft is None:
                    aircraft = AircraftDB(
                        icao24=obs.icao24,
                        callsign=obs.callsign,
                        origin_country=obs.origin_country
                    )

                    session.add(aircraft)

                else:
                    aircraft.callsign = obs.callsign
                    aircraft.origin_country = obs.origin_country

                # Vérification des doublons en base
                existing = session.query(
                    ObservationDB
                ).filter_by(
                    icao24=obs.icao24,
                    observed_at=obs.observed_at
                ).first()

                if existing is not None:
                    continue

                new_observation = ObservationDB(
                    icao24=obs.icao24,
                    observed_at=obs.observed_at,
                    time_position=obs.time_position,
                    last_contact=obs.last_contact,
                    latitude=obs.latitude,
                    longitude=obs.longitude,
                    altitude=obs.altitude,
                    velocity=obs.velocity,
                    true_track=obs.true_track,
                    vertical_rate=obs.vertical_rate,
                    on_ground=obs.on_ground
                )

                session.add(new_observation)
                saved += 1

            session.commit()

            return saved

        except Exception:
            session.rollback()
            raise

        finally:
            session.close()

    def close(self):
        self.engine.dispose()
