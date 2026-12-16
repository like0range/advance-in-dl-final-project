import base64, csv, glob, json, zipfile, struct, sys
from pathlib import Path

z, h = [zipfile.ZipFile(p) for p in sys.argv[1:]]
assert z.testzip() is None
out = Path("EXP09")
out.mkdir(exist_ok=True)
cases = {
    (1103, 472): (
        "Peak detector → ADC",
        "arrow",
        "Vertical arrow enters the ADC from the peak detector.",
    ),
    (144, 464): (
        "Current to PWM → Phase detector",
        "arrow",
        "Bent wire ends at the upper left input of the phase detector.",
    ),
    (277, 550): (
        "Phase detector → Control algorithm",
        "wrong_wire",
        "The lower input is driven by the receiver along a wire at x≈280. The real phase detector output enters the upper input near y=524.",
    ),
    (948, 408): (
        "SAR logic → capacitor array",
        "arrow",
        "The SSAM and DOUT control bus points left into the array.",
    ),
    (686, 368): (
        "Capacitor array → comparator",
        "inferred",
        "The array top plate connects to the minus input. Comparator polarity supports direction without an explicit arrow.",
    ),
    (867, 325): (
        "Comparator → SAR logic",
        "arrow",
        "The comparator output arrow enters the logic block.",
    ),
}
cases[276, 550] = cases[277, 550]
rows = []
html = """<!doctype html><meta charset=utf-8><title>EXP09 · Directed connections</title><style>body{max-width:1050px;margin:3em auto;padding:1em;font:17px/1.5 system-ui;color:#153047}section{border-top:2px solid #8cbabd;margin-top:2em}svg{width:100%}button{padding:8px}body.hide circle{display:none}</style><h1>EXP09 · Directed connections</h1><p>Visual audit of the final EXP08 outputs on five test figures. Both methods produced edges on two figures. The circles mark predicted endpoints. Blue marks the source and orange marks the destination. Toggle to inspect the underlying wire.</p><button onclick="document.body.classList.toggle('hide')">Toggle markers</button><p>Combined has three explicit arrows, one direction inferred from a comparator input and one wrong wire. YOLO11-S has three explicit arrows and one wrong wire. The wrong wire still gives a valid block pair via another path. Counts apply only to predicted edges. Complete directed reference graphs were unavailable.</p>"""
for f in sorted(z.namelist()):
    if not f.endswith("10_variants.json"):
        continue
    m = f.split("/")[1]
    i = f.split("/")[-2]
    b = json.loads(
        z.read(
            next(x for x in z.namelist() if x.startswith(m + "/") and x.endswith("/" + i + ".json"))
        )
    )["blocks"]
    p = {a["id"]: list(map(round, a["xy"])) for k in b for a in k["ports"]}
    stages = json.loads(z.read(f))
    for e in stages["g2_h_i_experimental"]["port_edges"]:
        s, d = e["src_port"], e["dst_port"]
        x, y = p[s]
        u, v = p[d]
        label, status, note = cases[x, y]
        stage = next(k for k, g in stages.items() if e in g["port_edges"])
        rows.append(
            dict(
                method=m,
                image=i,
                first_stage=stage,
                src=s,
                dst=d,
                x=x,
                y=y,
                end_x=u,
                end_y=v,
                block_pair=label,
                wire=status,
                reason=note,
            )
        )
        png = h.read(next(a for a in h.namelist() if a.endswith("/images/" + i + ".png")))
        w, l = struct.unpack(">II", png[16:24])
        html += f'<section><h2>{len(rows)} · {label}</h2>{m} / {i} / {stage} / {s} → {d}<p><b>{status}</b> · {note}</p><svg viewBox="0 0 {w} {l}"><image width="{w}" height="{l}" href="data:image/png;base64,{base64.b64encode(png).decode()}"/><circle cx="{x}" cy="{y}" r="10" fill="none" stroke="#1476eb" stroke-width="3"/><circle cx="{u}" cy="{v}" r="10" fill="none" stroke="#f75000" stroke-width="3"/></svg></section>'
assert len(rows) == 9
(out / "review.html").write_text(html)
with (out / "edges.csv").open("w") as fp:
    c = csv.DictWriter(fp, fieldnames=rows[0])
    c.writeheader()
    c.writerows(rows)
for a in ["coverage.csv", "graph_images.csv"]:
    (out / a).write_bytes(z.read(a))
