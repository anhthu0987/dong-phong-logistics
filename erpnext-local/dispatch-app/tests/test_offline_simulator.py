import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from dp_dispatch.dp_dispatch import simulator


class OfflineTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.config=dict(api_key='key',api_secret='secret',vehicle='V',delivery_trip='T',
            interval_seconds=0,recovery_attempts=0,buffer_path=str(Path(self.tmp.name)/'gps.sqlite3'),
            route=[(10,106),(10.01,106),(10.02,106)])
        self.response=Mock(status_code=200);self.response.json.return_value={'message':{'status':'success'}}

    @patch('builtins.print')
    def test_network_loss_survives_restart(self,_):
        with patch.object(simulator.requests,'post',side_effect=simulator.requests.ConnectionError):
            self.assertEqual(simulator.run_simulation(self.config)['pending'],3)
        sent=[]
        def post(*args,**kw):sent.append(kw['data']);return self.response
        with patch.object(simulator.requests,'post',side_effect=post):
            r=simulator.run_simulation({**self.config,'replay_only':True,'recovery_attempts':1})
        self.assertEqual(r['pending'],0);self.assertEqual(len(sent),3)
        self.assertGreaterEqual(sent[0]['recorded_at'],sent[-1]['recorded_at'])
        self.assertEqual(len({p['source_event_id'] for p in sent}),3)

    @patch('builtins.print')
    def test_tunnel_no_fix_creates_no_fake_points(self,_):
        with patch.object(simulator.requests,'post',return_value=self.response) as post:
            r=simulator.run_simulation({**self.config,'no_fix_points':[2]})
        self.assertEqual(r['captured'],2);self.assertEqual(r['skipped_no_fix'],1);self.assertEqual(post.call_count,2)

    @patch('builtins.print')
    def test_lost_ack_retries_same_id_and_time(self,_):
        self.config['route']=[(10,106)]
        payload=[]
        def failed(*a,**kw):payload.append(kw['data']);raise simulator.requests.Timeout()
        with patch.object(simulator.requests,'post',side_effect=failed):simulator.run_simulation(self.config)
        self.response.json.return_value={'message':{'status':'ignored'}}
        with patch.object(simulator.requests,'post',return_value=self.response) as post:
            r=simulator.run_simulation({**self.config,'replay_only':True,'recovery_attempts':1})
        self.assertEqual(post.call_args.kwargs['data'],payload[0]);self.assertEqual(r['pending'],0)
