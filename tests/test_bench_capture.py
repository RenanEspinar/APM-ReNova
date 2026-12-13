import contextlib
import importlib.util
import io
import json
import pathlib
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

path=pathlib.Path(__file__).resolve().parents[1]/"tools/bench_capture.py"
spec=importlib.util.spec_from_file_location("capture",path)
capture=importlib.util.module_from_spec(spec);spec.loader.exec_module(capture)

class Packet:
    def __init__(self,kind,**values):self.kind=kind;self.__dict__.update(values)
    def get_srcSystem(self):return 1
    def get_srcComponent(self):return 1
    def get_type(self):return self.kind
    def get_msgbuf(self):return b"\xfe\x00"
    def to_dict(self):return dict(self.__dict__)

class Link:
    def __init__(self,packets,armed=False):
        self.packets=list(packets);self.closed=False;self.sent=[];self.armed=armed
        self.mav=types.SimpleNamespace(**{name:self.record(name) for name in
            ("param_request_list_send","param_request_read_send","request_data_stream_send","heartbeat_send")})
    def record(self,name):return lambda *args:self.sent.append((name,args))
    def wait_heartbeat(self,timeout):return Packet("HEARTBEAT",base_mode=128 if self.armed else 0)
    def recv_match(self,**kwargs):return self.packets.pop(0) if self.packets else None
    def close(self):self.closed=True

class CaptureTests(unittest.TestCase):
    def record(self,link):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        out=pathlib.Path(temp.name)/"capture"
        clock=[0.0]
        def tick():clock[0]+=.05;return clock[0]
        fake=types.SimpleNamespace(mavlink_connection=lambda *a,**kw:link)
        argv=[str(path),"--port","FAKE","--seconds","2","--hardware","synthetic","--out",str(out)]
        with patch.object(sys,"argv",argv),patch.dict(sys.modules,{"pymavlink":types.SimpleNamespace(mavutil=fake)}),\
             patch.object(capture.time,"monotonic",tick),contextlib.redirect_stdout(io.StringIO()):
            if link.armed:
                with self.assertRaisesRegex(RuntimeError,"Armed"):capture.main()
            else:capture.main()
        self.assertTrue(link.closed)
        self.assertTrue((out/"SHA256SUMS.txt").exists())
        return json.loads((out/"summary.json").read_text())
    def test_complete_read_only_enumeration(self):
        link=Link([Packet("PARAM_VALUE",param_count=2,param_index=i,param_id=f"P{i}",param_value=1,param_type=9) for i in range(2)])
        result=self.record(link)
        self.assertTrue(result["parameter_enumeration_complete"])
        self.assertEqual(result["missing_parameter_indices"],[])
        self.assertEqual(link.sent[0][0],"param_request_list_send")
        self.assertFalse(result["peak_stack_measured"])
    def test_missing_and_conflicting_parameters_fail_evidence_gate(self):
        link=Link([Packet("PARAM_VALUE",param_count=3,param_index=0,param_id=k,param_value=1,param_type=9) for k in ("P0","WRONG")])
        result=self.record(link)
        self.assertFalse(result["parameter_enumeration_complete"])
        self.assertEqual(result["missing_parameter_indices"],[1,2])
        self.assertEqual(len(result["parameter_id_conflicts"]),1)
    def test_armed_vehicle_aborts_before_requests(self):
        link=Link([],armed=True);result=self.record(link)
        self.assertTrue(result["armed_abort"])
        self.assertEqual(link.sent,[])
        self.assertEqual(result["status"],"incomplete")
    def test_no_parameters_is_not_a_success(self):
        result=self.record(Link([]))
        self.assertFalse(result["parameter_enumeration_complete"])
    def test_duplicate_names_at_different_indices_are_incomplete(self):
        link=Link([Packet("PARAM_VALUE",param_count=2,param_index=i,param_id="SAME",param_value=1,param_type=9) for i in range(2)])
        result=self.record(link)
        self.assertFalse(result["parameter_enumeration_complete"])
        self.assertEqual(result["duplicate_parameter_names"],["SAME"])

if __name__=="__main__":unittest.main()
