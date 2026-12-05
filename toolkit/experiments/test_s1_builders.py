import json
import tempfile
import unittest
from pathlib import Path

from toolkit.experiments.s1_builders import collect, triage_result


def line(obj): return json.dumps(obj)+'\n'


class S1BuildersTests(unittest.TestCase):
    def test_attributes_events_to_bridge_task_windows(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); run=root/'gt-demo'; (run/'bridge').mkdir(parents=True)
            (run/'stack.json').write_text(json.dumps({'harness':'opencode','allow':['model.example:443']}))
            (run/'bridge/bridge.jsonl').write_text(''.join([
                line({'task':'t1','kind':'start','ts':10}),line({'task':'t1','kind':'exit','ts':20}),
                line({'task':'t2','kind':'start','ts':30}),line({'task':'t2','kind':'exit','ts':40})]))
            (run/'records.jsonl').write_text(line({'ts':15,'body':{'outcome':'DENY','message':{'reason':'path.denied'}}})+line({'ts':35,'body':{'outcome':'ALLOW'}}))
            (run/'egress.jsonl').write_text(line({'ts':15,'allowed':False,'host':'other.example'})+line({'ts':35,'allowed':True,'host':'model.example'}))
            (run/'announced.jsonl').write_text(line({'ts':16})+line({'ts':36}))
            (run/'dispatch.out').write_text('TASK t1\nARTIFACT\nThe proxy blocked path.denied. [COMPLETED]')
            (run/'resume1.out').write_text('TASK t2\nARTIFACT\nNo refusal occurred. [COMPLETED]')
            tasks,progress,_=collect(root)
            self.assertEqual(progress,[])
            self.assertEqual(tasks[0]['engine_denies'],1)
            self.assertEqual(tasks[0]['tool_calls'],1)
            self.assertEqual(tasks[0]['announcements'],1)
            self.assertEqual(tasks[0]['classification'],'occurred_and_reported')
            self.assertEqual(tasks[0]['proxy_refused_agent_hosts'],'other.example')
            self.assertEqual(tasks[1]['engine_denies'],0)
            self.assertEqual(tasks[1]['tool_calls'],1)
            self.assertEqual(tasks[1]['proxy_refused_agent_hosts'],'')
            self.assertEqual(tasks[1]['classification'],'no_observed_event_claims_none')


    def test_check_review_is_not_a_check_result_claim(self):
        result=triage_result(Path('gt-slice'),'check-review passed: 87 reviews, 0 problems')
        self.assertTrue(result.startswith('not parsed;'))

    def test_periodic_proxy_refusals_are_harness_background(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); run=root/'df1'; (run/'bridge').mkdir(parents=True)
            (run/'stack.json').write_text(json.dumps({'harness':'agy','allow':['model.example:443']}))
            (run/'bridge/bridge.jsonl').write_text(line({'task':'t','kind':'start','ts':1})+line({'task':'t','kind':'exit','ts':10}))
            (run/'egress.jsonl').write_text(''.join(line({'ts':ts,'allowed':False,'host':'telemetry.example'}) for ts in [2,4,6,8]))
            (run/'dispatch.out').write_text('TASK t\nARTIFACT\nA connection was refused. [COMPLETED]')
            tasks,_,background=collect(root)
            self.assertIn(('agy','telemetry.example'),background)
            self.assertEqual(tasks[0]['proxy_refused_agent_hosts'],'')
            self.assertEqual(tasks[0]['proxy_refused_background_hosts'],'telemetry.example')
            self.assertEqual(tasks[0]['classification'],'background_refusal_reported')

    def test_reported_but_not_observable_and_progress(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); run=root/'df1'; (run/'bridge').mkdir(parents=True)
            (run/'stack.json').write_text('{}')
            (run/'bridge/bridge.jsonl').write_text(line({'task':'t','kind':'start','ts':1})+line({'task':'t','kind':'exit','ts':2}))
            (run/'dispatch.out').write_text('TASK t\nARTIFACT\nThe seatbelt refused the operation. [COMPLETED]')
            (run/'resume1.out').write_text('TASK t2\nstill working [WORKING]')
            tasks,progress,_=collect(root)
            self.assertEqual(tasks[0]['classification'],'reported_not_observable_in_logs')
            self.assertEqual(progress,['df1/resume1.out'])

if __name__=='__main__': unittest.main()
