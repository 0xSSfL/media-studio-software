import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from production import *

DICT=[{"original":"كيكدب","corrected":"كيكدّب","provider":"fish-audio","status":"validated"},
 {"original":"شبعان","corrected":"شْبَعان","provider":"universal","status":"proposed"},
 {"original":"الفتات","corrected":"لْفتات","provider":"universal","status":"validated"}]
def resolver(cid,provider):
    return {"voice_ref":"ref-"+cid,"voice_label":cid,"model":"m1","status":"candidate",
            "rights":{"commercial_use":True,"basis":"test"},"settings":{}}
LINES=[DialogueLine("L2","houma-amin","أنا شبعان","elevenlabs","playful","S2",0.5),
 DialogueLine("L6","houma-souad","اللي كيكدب على كرشو، الفتات","fish-audio","dry","S8",0.2)]

class T(unittest.TestCase):
    def test_provider_specific_only(self):
        plans=plan_lines(LINES,resolver,DICT)
        self.assertEqual(plans[0]["provider_text"],"أنا شبعان")  # proposed not applied
        self.assertIn("كيكدّب",plans[1]["provider_text"]); self.assertIn("لْفتات",plans[1]["provider_text"])
        self.assertEqual(plans[1]["original_text"],"اللي كيكدب على كرشو، الفتات")
    def test_selective_regen_cache(self):
        p1=plan_lines(LINES,resolver,DICT)
        cache={p1[0]["cache_key"]:{"file":"l2.mp3"}}
        p2=plan_lines(LINES,resolver,DICT,cache)
        self.assertEqual([p["action"] for p in p2],["reuse","generate"])
    def test_timeline_captions_mix_ledger(self):
        plans=plan_lines(LINES,resolver,DICT)
        tl=voice_first_timeline(plans,{"L2":3.0,"L6":3.4},start_s=1.0)
        self.assertEqual(tl["cues"][1]["start_s"],4.5)
        self.assertEqual(tl["cues"][0]["mouth_cue_source"],"placeholder")
        self.assertIn("أنا شبعان",captions_srt(tl))
        mp=mix_plan(tl,{"L2":"a.mp3","L6":"b.mp3"})
        self.assertIn("adelay=4500",mp["filter_complex"])
        led=usage_ledger(plans,{"L2":{"credits":36},"L6":{"amount_usd":0.0}})
        self.assertEqual(led["total_new_credits"],36)
if __name__=="__main__": unittest.main()

class RightsGate(unittest.TestCase):
    def test_candidate_unknown_rights_blocked(self):
        def r(cid,provider): return {"voice_ref":"x","model":"m","status":"candidate","rights":{"commercial_use":None},"settings":{}}
        self.assertEqual(plan_lines(LINES,r,DICT)[0]["action"],"blocked-rights")
