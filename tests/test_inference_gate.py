"""Ensure heavyweight local inference requests share one bounded slot."""

import unittest

from backend.app.ai_services.inference_gate import InferenceGate
from backend.app.errors import InferenceBusyError


class InferenceGateTest(unittest.TestCase):
    def test_second_heavy_task_fails_promptly_while_slot_is_in_use(self):
        gate = InferenceGate(wait_seconds=0.01)
        with gate.slot("first task"):
            with self.assertRaisesRegex(InferenceBusyError, "Local AI is busy"):
                with gate.slot("second task"):
                    self.fail("Concurrent model work should not enter the slot")

        with gate.slot("task after release"):
            pass


if __name__ == "__main__":
    unittest.main()
