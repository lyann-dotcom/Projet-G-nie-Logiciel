
# data_processing/processor.py

from .cleaner import DataCleaner
from .transformer import DataTransformer
from .database import DatabaseManager


class DataProcessor:

    def __init__(self, database_manager):

        self.cleaner = DataCleaner()
        self.transformer = DataTransformer()
        self.database = database_manager

    def process(self, observations):

        print("1. Nettoyage des données...")

        cleaned = self.cleaner.clean_batch(
            observations
        )

        print(f"Observations valides : {len(cleaned)}")

        print("2. Transformation des données...")

        transformed = self.transformer.transform_batch(
            cleaned
        )

        print("3. Enregistrement PostgreSQL...")

        saved = self.database.save_observations(
            transformed
        )

        print(f"Observations enregistrées : {saved}")

        return transformed
