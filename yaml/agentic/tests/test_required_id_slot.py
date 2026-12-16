import json
import unittest
from pathlib import Path

from linkml.generators.jsonschemagen import JsonSchemaGenerator


ROOT = Path(__file__).resolve().parents[3]
SCHEMA = ROOT / "yaml" / "agentic" / "agentic.yaml"
UUID_PATTERN = r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
EXPECTED_ID_CLASSES = {
    "Assessment",
    "InformationEnvelope",
    "InformationItem",
    "Observation",
    "ObservationsCollection",
    "SOSAExtendedFeatureOfInterest",
    "SOSAFeatureOfInterest",
    "SOSAObservableProperty",
    "SOSAObservation",
    "SOSAProcedure",
    "SOSASensor",
}


class RequiredIDSlotTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = json.loads(JsonSchemaGenerator(str(SCHEMA)).serialize())

    def test_every_id_slot_is_required_and_uses_the_uuid_pattern(self):
        definitions = self.schema["$defs"]
        id_classes = {
            name
            for name, definition in definitions.items()
            if "id" in definition.get("properties", {})
        }
        self.assertTrue(EXPECTED_ID_CLASSES.issubset(id_classes))
        for name in id_classes:
            with self.subTest(class_name=name):
                definition = definitions[name]
                self.assertIn("id", definition.get("required", []))
                self.assertEqual(
                    definition["properties"]["id"].get("pattern"),
                    UUID_PATTERN,
                )


if __name__ == "__main__":
    unittest.main()
