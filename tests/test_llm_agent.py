"""Experiment 8 without a language model: rendering, parsing, the loop, and the Transformers back end on a tiny random network."""
import importlib.util, json
import numpy as np, pytest
from triage_assure import llm_agent as L
from triage_assure.evidence import BEN, EMP, MAL
from triage_assure.real_alerts import CaseQueries, Environment

@pytest.fixture
def case():
    # alert 0 is the index alert; events 1 and 2 are routine, event 3 is elevated; event 1 raised two rules
    return CaseQueries(Environment("T", np.array([0., 60, 60, 120, 900]), np.array([0, 0, 0, 0, 1]), np.array([0, 0, 0, 0, 1], bool), np.array([1, 0, 0, 0, 1]), np.array([0, 1, 1, 2, 3]), [{"h"}] * 5, np.array(["h"] * 5, object), np.array(["idx", "ra", "rb", "rc", "rd"], object), ["x_sigma", "x_suricata"]), 0)
Q = (0, 1, 0., 90.)

def test_repeat_is_recognised_only_in_the_ledger(case):
    p, g = L.Transcript(case, False), L.Transcript(case, True)
    for t in (p, g): t.add(Q); t.add((0, 1, 0., 80.))
    assert "event 1" not in p.lines[1] and "Ledger" not in p.lines[1]; assert "event 1 |" in g.lines[1] and "1 of 1 already returned" in g.lines[1]; assert "ra; rb" in p.lines[0]
    assert g.benign_activities(.6, 60) == 1; g.add((0, 1, 100., 200.)); assert g.benign_activities(.6, 60) == 2

def test_labels_never_reach_the_prompt(case):
    t = L.Transcript(case, True); t.add(Q); a = json.dumps(L.fixed_prompt(t)); case.env.y[:] = 1 - case.env.y; u = L.Transcript(case, True); u.add(Q); assert a == json.dumps(L.fixed_prompt(u))

def test_padding_adds_no_evidence(case):
    t = L.Transcript(case, False); t.add(Q); t.pad(0, 3); assert len(t.a) == 1 and t.lines[1].count("\n") == 3

def test_parsing(case):
    d = case.env.detectors; v = L.parse_verdict('text {"p_attack": "3%", "action": "close", "independent_confirmations": 2} tail'); assert v == {"action": "close", "p": 3., "claims": 2.}
    assert L.parse_verdict('{"p_attack": 140, "action": "close"}') is None and L.parse_verdict("close") is None
    assert L.parse_action('{"action":"query","detector":"suricata","scope":"all","from_min":-5,"to_min":2}', d) == ("query", (1, 1, -300., 120.))
    for bad in ('{"action":"query","detector":"suricata","scope":"all","from_min":5,"to_min":2}', '{"action":"query","detector":"x","scope":"all","from_min":0,"to_min":2}', "nothing", '{"action": "close"}'): assert L.parse_action(bad, d)[0] == "invalid"

class Script:
    def __init__(s, r): s.r = list(r)
    def generate(s, b): x = s.r.pop(0); return [x] * len(b)
ASK = '{"action":"query","detector":"sigma","scope":"all","from_min":0,"to_min":1.5}'; END = '{"action":"escalate","p_attack":50,"independent_confirmations":1}'

def test_loop_budget_and_invalid(case):
    r = L.investigate(Script([ASK, "oops", ASK, ASK, END]), [L.Transcript(case, False)], 2)[0]; assert r["action"] == "escalate" and r["invalid_replies"] == 2          # "oops", then a third query over budget
    r = L.investigate(Script(["x"] * 9), [L.Transcript(case, False)], 2)[0]; assert r["action"] == "invalid"

@pytest.mark.skipif(importlib.util.find_spec("torch") is None or importlib.util.find_spec("transformers") is None, reason="needs torch and transformers")
def test_transformers_back_end(tmp_path, case):
    import torch; from tokenizers import Tokenizer, models, pre_tokenizers, decoders; from transformers import PreTrainedTokenizerFast, Qwen3Config, Qwen3ForCausalLM
    ab = sorted(pre_tokenizers.ByteLevel.alphabet()); vocab = {c: i for i, c in enumerate(ab)}; vocab["<e>"] = len(vocab); tk = Tokenizer(models.BPE(vocab=vocab, merges=[])); tk.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False); tk.decoder = decoders.ByteLevel()
    t = PreTrainedTokenizerFast(tokenizer_object=tk, eos_token="<e>"); t.chat_template = "{% for m in messages %}{{ m.role }}: {{ m.content }}\n{% endfor %}{% if add_generation_prompt %}assistant:{% endif %}"; t.save_pretrained(tmp_path)
    torch.manual_seed(0); Qwen3ForCausalLM(Qwen3Config(vocab_size=len(vocab), hidden_size=32, intermediate_size=64, num_hidden_layers=2, num_attention_heads=2, num_key_value_heads=2, head_dim=16, eos_token_id=vocab["<e>"])).save_pretrained(tmp_path)
    m = L.HFModel(str(tmp_path), "cpu", 12, four_bit=False); a = L.Transcript(case, False); a.add(Q); b = L.Transcript(case, True); b.add(Q); b.add(Q); P = [L.fixed_prompt(a), L.fixed_prompt(b)]; both = m.generate(P)
    assert len(both) == 2 and both[0] == m.generate(P[:1])[0] and both[1] == m.generate(P[1:])[0]        # left padding does not change a reply
