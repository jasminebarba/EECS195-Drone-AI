import json
import unittest
from unittest.mock import Mock

from zotgpt_drone_agent import analyze


class TextSummaryTests(unittest.TestCase):
    def test_only_aggregate_data_is_sent(self):
        client = Mock()
        create = client.chat.completions.create
        create.return_value.choices = [Mock()]
        create.return_value.choices[0].message.content = "  No readings. "
        report = {"minimum_battery_pct": None}
        self.assertEqual(analyze(client, "test", report), "No readings.")
        create.assert_called_once()
        payload = create.call_args.kwargs["messages"][-1]["content"]
        self.assertEqual(json.loads(payload), report)

    def test_empty_response(self):
        client = Mock()
        client.chat.completions.create.return_value.choices = [Mock()]
        client.chat.completions.create.return_value.choices[0].message.content = " "
        with self.assertRaises(ValueError):
            analyze(client, "test", {})
