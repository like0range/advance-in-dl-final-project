import numpy as np
from graphs import stages

im = np.full((120, 120), 255, np.uint8)
im[60, 10:101] = 0
im[60:101, 60] = 0
t = dict(image="fixture", blocks=[], nets=[], unmatched_ports=[])
d = dict(port_roles={}, unknown=[], port_edges=[], signal_edges=[])


def counts():
    return [c["block_edges"] for _, c, _ in stages(t, d, im)]


assert counts() == [0] * 4
a, b, c = [
    dict(owner=i, id=i, xy=p) for i, p in zip("abc", ([10, 60], [100, 60], [60, 100]))
]
net = dict(id="n", ports=[a, b], segments=[dict(endpoints=[a["xy"], b["xy"]])])
t["nets"] = [net]
unknown = dict(role="unknown", reason="no_evidence", evidence=[])
d.update(
    unknown=[dict(net_id="n", ports=["a", "b"])],
    port_roles=dict(
        a=dict(
            role="output",
            reason="agreement",
            evidence=[dict(source="triangle_orientation", role="output")],
        ),
        b=unknown,
    ),
)
assert counts() == [0, 1, 1, 1]
d.update(
    signal_edges=[{"from": "a", "to": "b"}],
    port_edges=[{"from": "a", "to": "b", "src_port": "a", "dst_port": "b"}],
)
assert counts() == [1] * 4
d.update(
    signal_edges=[{"from": "b", "to": "a"}],
    port_edges=[{"from": "b", "to": "a", "src_port": "b", "dst_port": "a"}],
)
assert counts() == [1] * 4
net["ports"].append(c)
net["segments"].append(dict(endpoints=[[60, 60], [60, 100]]))
t["blocks"] = [
    dict(id=i, bbox_xyxy=box)
    for i, box in zip("abc", ([0, 35, 10, 85], [100, 35, 119, 85], [35, 100, 85, 119]))
]
d.update(
    signal_edges=[{"from": "a", "to": "b"}],
    port_edges=[{"from": "a", "to": "b", "src_port": "a", "dst_port": "b"}],
    unknown=[dict(net_id="n", ports=["c"])],
)
d["port_roles"].update(b=dict(role="input", reason="agreement"), c=unknown)
assert counts() == [1, 1, 1, 2]
print("Graph stage checks passed")
