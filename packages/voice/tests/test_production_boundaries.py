import math
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from production import DialogueLine, plan_lines, voice_first_timeline, usage_ledger
from voice import validate_cues, placeholder_mouth_cues

def resolver(rights, model="fish-audio/s3-pro:free"):
    return lambda *args: {"voice_ref":"ref","model":model,"status":"locked",
                         "rights":{"commercial_use":rights,"basis":"test fixture"},"settings":{}}

class TestExplicitRights(unittest.TestCase):
    def setUp(self):
        self.lines=[DialogueLine("L1","child","صافي",provider="fish-audio")]
    def test_selected_noncommercial_is_blocked_by_default(self):
        self.assertEqual(plan_lines(self.lines,resolver(False),[])[0]["action"],"blocked-rights")
    def test_free_route_stays_blocked_even_if_catalogue_claims_commercial(self):
        self.assertEqual(plan_lines(self.lines,resolver(True),[])[0]["action"],"blocked-rights")
    def test_explicit_private_evaluation_allowed_and_not_commercial(self):
        p=plan_lines(self.lines,resolver(False),[],purpose="private-evaluation")[0]
        self.assertEqual(p["action"],"generate")
        self.assertEqual(p["purpose"],"private-evaluation")
    def test_cache_never_bypasses_revoked_rights(self):
        approved=resolver(True,model="fish-audio/s3-pro")
        blocked=resolver(False,model="fish-audio/s3-pro")
        key=plan_lines(self.lines,approved,[])[0]["cache_key"]
        p=plan_lines(self.lines,blocked,[],cache={key:{"file":"existing.wav"}})[0]
        self.assertEqual(p["action"],"blocked-rights")
        self.assertIsNone(p["stem"])

    def test_evaluation_cache_is_not_promoted_to_commercial_cache(self):
        private=resolver(False,model="fish-audio/s3-pro")
        approved=resolver(True,model="fish-audio/s3-pro")
        key=plan_lines(self.lines,private,[],purpose="private-evaluation")[0]["cache_key"]
        result=plan_lines(self.lines,approved,[],cache={key:{"file":"eval.wav"}})[0]
        self.assertEqual(result["action"],"generate")
        self.assertIsNone(result["stem"])

    def test_retired_voice_cannot_report_commercial_use(self):
        retired=lambda *args: {**resolver(True,model="fish-audio/s3-pro")(*args),
                               "status":"retired"}
        plans=plan_lines(self.lines,retired,[])
        self.assertEqual(plans[0]["action"],"blocked-rights")
        self.assertFalse(plans[0]["commercial_allowed"])
        self.assertFalse(usage_ledger(plans,{})["rows"][0]["commercial_use"])

    def test_unselected_voice_cannot_enter_commercial_or_private_plan(self):
        for status in ("candidate", None, "unknown"):
            def unselected(*args):
                return {**resolver(True, model="fish-audio/s3-pro")(*args), "status": status}
            for purpose in ("commercial", "private-evaluation"):
                p=plan_lines(self.lines, unselected, [], purpose=purpose)[0]
                self.assertEqual(p["action"], "blocked-rights")
                self.assertFalse(p["commercial_allowed"])

    def test_blocked_commercial_plan_cannot_enter_voice_timeline(self):
        plans=plan_lines(self.lines,resolver(False),[])
        with self.assertRaises(ValueError):
            voice_first_timeline(plans,{"L1":1.0})

class TestTimingBoundaries(unittest.TestCase):
    def test_nan_cues_are_invalid(self):
        doc={"schema_version":"voice-timing-cues/1","lines":[{"line_id":"L1","character_id":"child","start_seconds":math.nan,
               "end_seconds":math.nan,"mouth_cues":[]}]}
        self.assertTrue(validate_cues(doc))
    def test_negative_duration_does_not_produce_timeline(self):
        line=DialogueLine("L1","child","hello")
        p=plan_lines([line],resolver(True,model="eleven_v4"),[])
        with self.assertRaises(ValueError):
            voice_first_timeline(p,{"L1":-2})
    def test_nonfinite_placeholder_rejected(self):
        with self.assertRaises(ValueError):
            placeholder_mouth_cues(math.nan)
    def test_nonfinite_pause_rejected(self):
        with self.assertRaises(ValueError):
            DialogueLine("L1","child","hello",pause_after_s=math.nan)
