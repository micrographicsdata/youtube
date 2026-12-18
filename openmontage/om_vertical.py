"""Vertical (9:16) cut for TikTok from an existing OpenMontage project. Added 15 Dec 2026 (owner step, 12 Dec 2026).

  python om_vertical.py <project_id>

Reads  projects/<id>/vertical.json:
  {"kicker": "RANSOMWARE", "title": "Short title for the card",
   "keep": ["s1", "s2", "s5", "s6"],            # optional; default = every section. First = title card, last = CTA.
   "points": [{"sections": ["s2"], "head": "Key point", "sub": "One supporting line"}, ...]}   # 3-4 points
Reuses the project's narration wavs and music (re-mixed for the kept sections), renders 1080x1920 with HyperFrames,
writes videos/<article>/vertical.mp4 (< 9.5 MB) and a safe-zone check image (TikTok: nothing branded below y 1450
or right of x 900). Look at the check image before pushing.
"""
import html as H, json, re, shutil, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import om_run as R  # noqa: E402  (fixes PATH, chdir to OpenMontage)

LEAD, GAP, TAIL = R.LEAD, R.GAP, R.TAIL
MAX_BYTES = int(9.5 * 1024 * 1024)

CSS = """
:root{--navy:#0b2545;--deep:#061a33;--panel:#12325c;--paper:#f3ebdd;--paper2:#e6d9c3;--amber:#e0a526;--light:#d6e2f2;--muted:#9fb3cf}
*{box-sizing:border-box}
body{margin:0;background:var(--deep);font-family:"Segoe UI",Inter,Arial,sans-serif;color:var(--paper)}
#root{position:relative;width:1080px;height:1920px;overflow:hidden}
.layer,.scene{position:absolute;left:0;top:0;width:1080px;height:1920px}
.fill{position:absolute;inset:0}.abs{position:absolute}
#bg{background:radial-gradient(900px 1100px at 70% 25%,#173d6b 0%,var(--navy) 48%,var(--deep) 100%)}
#grain{opacity:.07;background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='240' height='240'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' seed='7'/></filter><rect width='240' height='240' filter='url(%23n)'/></svg>")}
#progress{left:0;top:0;width:1080px;height:10px;background:var(--amber);transform-origin:0 50%}
#brand{left:120px;top:250px;width:740px;font-size:28px;letter-spacing:7px;color:var(--muted);font-weight:600}
#strip{position:absolute;left:0;top:1560px;width:2400px;height:64px;background:#0a0f17;opacity:.5}
#strip .perf{position:absolute;top:8px;width:2400px;height:10px;background:repeating-linear-gradient(90deg,transparent 0 18px,#3a3f48 18px 32px)}
#strip .perf.b{top:46px}
#strip .frames{position:absolute;top:22px;width:2400px;height:20px;background:repeating-linear-gradient(90deg,#2a2116 0 150px,#0a0f17 150px 160px)}
.kick{left:120px;top:340px;width:740px;font-size:34px;letter-spacing:7px;text-transform:uppercase;color:var(--amber);font-weight:700}
.rule{left:120px;top:402px;width:220px;height:8px;background:var(--amber);transform-origin:0 50%}
.h{left:120px;top:450px;width:740px;font-family:Georgia,"Times New Roman",serif;font-weight:400;margin:0;line-height:1.12}
.h.t{font-size:84px}.h.p{font-size:78px}
.sub{left:120px;width:740px;font-size:44px;line-height:1.32;color:var(--light);padding:26px 30px;background:var(--panel);border-left:10px solid var(--amber)}
.num{left:440px;top:1020px;width:420px;font-family:Georgia,serif;font-size:520px;line-height:1;color:var(--amber);opacity:.09;text-align:right}
#caps{left:120px;top:1070px;width:740px;height:380px}
.cap{position:absolute;left:0;top:0;width:740px;font-size:42px;line-height:1.3;font-weight:600;color:var(--paper);padding:0 0 0 28px;border-left:8px solid var(--amber)}
.cap.long{font-size:37px}
#j-fill{background:radial-gradient(900px 1000px at 50% 35%,#12325c 0%,var(--navy) 55%,var(--deep) 100%)}
#j-brand{left:120px;top:340px;width:740px;font-size:30px;letter-spacing:9px;color:var(--muted);font-weight:600}
#j-rule{left:120px;top:402px;width:220px;height:8px;background:var(--amber);transform-origin:0 50%}
#j-cta{left:120px;top:440px;width:740px;font-family:Georgia,serif;font-size:124px;line-height:1.04;margin:0;font-weight:400}
#j-sub{left:120px;top:730px;width:740px;font-size:44px;line-height:1.3;color:var(--light)}
#j-url{left:120px;top:880px;font-size:42px;font-weight:700;color:var(--deep);background:var(--amber);padding:16px 28px;border-radius:8px}
#j-tel{left:120px;top:985px;width:740px;font-size:36px;color:var(--paper)}
"""


def esc(s):
    return H.escape(s, quote=False)


def main(pid):
    P = R.proj(pid)
    S = json.loads((P / "spec.json").read_text(encoding="utf-8"))
    V = json.loads((P / "vertical.json").read_text(encoding="utf-8"))
    ids = [s["id"] for s in S["sections"]]
    keep = V.get("keep") or ids
    if keep[-1] != ids[-1]:
        R.fail("keep must end with the CTA section")
    by = {s["id"]: s for s in S["sections"]}
    W = P / "hyperframes-vertical"
    (W / "assets").mkdir(parents=True, exist_ok=True)

    # timeline + mix from the same narration files
    t, secs = LEAD, []
    for i in keep:
        f = P / "assets" / "audio" / f"narration-{i}.wav"
        d = R.dur(f)
        secs.append({"id": i, "file": f, "start": round(t, 2), "end": round(t + d, 2), "text": by[i]["text"]})
        t += d + GAP
    total = round(secs[-1]["end"] + TAIL, 2)
    if not 60 <= total <= 90:
        R.fail(f"vertical cut is {total}s; must be 60-90 s (adjust keep)")
    end_start = secs[-1]["start"]
    sentences = []
    for s in secs:
        parts = [p.strip() for p in re.split(r"(?<=[.?!])\s+", s["text"]) if p.strip()]
        span = s["end"] - s["start"] - 0.35 * (len(parts) - 1)
        chars = sum(len(p) for p in parts)
        c = s["start"]
        for p in parts:
            d = span * len(p) / chars
            sentences.append({"text": p.replace(" dot com", ".com"), "start": round(c, 2), "end": round(c + d, 2)})
            c += d + 0.35
    inputs, filt = [], []
    for i, s in enumerate(secs):
        inputs += ["-i", str(s["file"])]
        ms = int(s["start"] * 1000)
        filt.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}[n{i}]")
    n = len(secs)
    filt.append("".join(f"[n{i}]" for i in range(n)) + f"amix=inputs={n}:normalize=0,apad=whole_dur={total}[nar]")
    inputs += ["-stream_loop", "-1", "-i", str(P / "assets" / "music" / "background_music.mp3")]
    filt.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{total},volume=0.16,afade=t=in:st=0:d=1.5,afade=t=out:st={total - 3.5}:d=3.5[mus]")
    filt.append("[nar]asplit=2[nar1][nar2]")
    filt.append("[mus][nar1]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=400[duck]")
    filt.append("[nar2][duck]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[out]")
    r = R.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(filt), "-map", "[out]", "-t", str(total), "-ar", "48000", str(W / "assets" / "mix.wav")])
    if r.returncode:
        R.fail("mix: " + r.stderr[-800:])
    shutil.copy(R.BRAND / "gsap.min.js", W / "assets" / "gsap.min.js")

    # scenes
    st = {s["id"]: s for s in secs}
    pts = V["points"]
    if not 3 <= len(pts) <= 4:
        R.fail("need 3-4 points")
    covered = [i for p in pts for i in p["sections"]]
    if covered != keep[1:-1]:
        R.fail(f"points must cover the middle sections in order: {keep[1:-1]} (got {covered})")
    sec_html, tw = [], []
    a, b = 0.0, st[keep[0]]["end"] + GAP / 2
    sec_html.append(f'<section id="v0" class="clip scene" data-start="0" data-duration="{round(b, 2)}" data-track-index="1">'
                    f'<div class="abs kick" id="v0k">{esc(V["kicker"])}</div><div class="abs rule" id="v0r"></div>'
                    f'<h1 class="abs h t" id="v0h">{esc(V["title"])}</h1></section>')
    tw += [f'scene("#v0", 0, {round(b, 2)}, 0.4);',
           'tl.fromTo("#v0k", {opacity:0, x:-30}, {opacity:1, x:0, duration:0.5, ease:"power2.out"}, 0.3);',
           'tl.fromTo("#v0r", {scaleX:0}, {scaleX:1, duration:0.7, ease:"power2.inOut"}, 0.5);',
           'tl.fromTo("#v0h", {opacity:0, y:50}, {opacity:1, y:0, duration:0.8, ease:"power3.out"}, 0.7);']
    for k, p in enumerate(pts, 1):
        a = st[p["sections"][0]]["start"] - GAP / 2
        b = st[p["sections"][-1]]["end"] + GAP / 2
        d = round(b - a, 2)
        lines = max(1, -(-len(p["head"]) // 16))
        sub_top = 450 + lines * 88 + 46
        sec_html.append(f'<section id="v{k}" class="clip scene" data-start="{round(a, 2)}" data-duration="{d}" data-track-index="1">'
                        f'<div class="abs num" id="v{k}n">{k}</div>'
                        f'<div class="abs kick" id="v{k}k">Point {k} of {len(pts)}</div><div class="abs rule" id="v{k}r"></div>'
                        f'<h2 class="abs h p" id="v{k}h">{esc(p["head"])}</h2>'
                        f'<div class="abs sub" id="v{k}s" style="top:{sub_top}px">{esc(p["sub"])}</div></section>')
        tw += [f'scene("#v{k}", {round(a, 2)}, {round(b, 2)}, 0.4);',
               f'tl.fromTo("#v{k}k", {{opacity:0, x:-30}}, {{opacity:1, x:0, duration:0.5, ease:"power2.out"}}, {round(a + 0.2, 2)});',
               f'tl.fromTo("#v{k}r", {{scaleX:0}}, {{scaleX:1, duration:0.7, ease:"power2.inOut"}}, {round(a + 0.35, 2)});',
               f'tl.fromTo("#v{k}h", {{opacity:0, y:50}}, {{opacity:1, y:0, duration:0.8, ease:"power3.out"}}, {round(a + 0.5, 2)});',
               f'tl.fromTo("#v{k}s", {{opacity:0, x:60}}, {{opacity:1, x:0, duration:0.7, ease:"power3.out"}}, {round(a + min(2.2, d * 0.3), 2)});',
               f'tl.fromTo("#v{k}n", {{y:60}}, {{y:-60, duration:{d}, ease:"none"}}, {round(a, 2)});']
    caps = []
    for i, s in enumerate(sentences):
        cls = "cap long" if len(s["text"]) > 130 else "cap"
        caps.append(f'<div class="{cls}" id="c{i}">{esc(s["text"])}</div>')
        tw.append(f'tl.fromTo("#c{i}", {{opacity:0, y:14}}, {{opacity:1, y:0, duration:0.25, ease:"power1.out"}}, {s["start"]});')
        tw.append(f'tl.to("#c{i}", {{opacity:0, duration:0.2}}, {round(s["end"] + 0.1, 2)});')
    E = end_start - GAP / 2
    doc = f"""<!doctype html>
<html lang="en"><head><meta charset="UTF-8" /><meta name="viewport" content="width=1080, height=1920" />
<title>{esc(S["title"])} (vertical)</title><script src="assets/gsap.min.js"></script><style>{CSS}</style></head>
<body>
<div id="root" data-composition-id="main" data-width="1080" data-height="1920" data-duration="{total}">
  <div id="base" class="clip layer" data-start="0" data-duration="{total}" data-track-index="0">
    <div id="bg" class="fill"></div><div id="grain" class="fill"></div>
    <div id="strip"><div class="perf"></div><div class="frames"></div><div class="perf b"></div></div>
    <div id="brand" class="abs">MICROGRAPHICS DATA</div>
    <div id="progress" class="abs"></div>
  </div>
  {chr(10).join(sec_html)}
  <section id="sJ" class="clip scene" data-start="{round(E, 2)}" data-duration="{round(total - E, 2)}" data-track-index="2">
    <div id="j-fill" class="fill"></div>
    <div id="j-brand" class="abs">MICROGRAPHICS DATA</div><div id="j-rule" class="abs"></div>
    <h2 id="j-cta" class="abs">Request a Quote</h2>
    <div id="j-sub" class="abs">{esc(V.get("cta_sub") or S["cta_sub"])}</div>
    <div id="j-url" class="abs">micrographicsdata.com</div>
    <div id="j-tel" class="abs">+65 6472 7255 &nbsp;·&nbsp; Singapore, since 1989</div>
  </section>
  <div id="capl" class="clip layer" data-start="0" data-duration="{total}" data-track-index="3"><div id="caps" class="abs">{"".join(caps)}</div></div>
  <audio id="mix" src="assets/mix.wav" data-start="0" data-duration="{total}" data-track-index="10" data-volume="1"></audio>
</div>
<script>
  window.__timelines = window.__timelines || {{}};
  const T = {total}, END = {round(E, 2)};
  const tl = gsap.timeline({{ paused: true }});
  function scene(id, a, b, fin = 0.5, fout = 0.4) {{
    tl.fromTo(id, {{ opacity: 0 }}, {{ opacity: 1, duration: fin, ease: "power1.out" }}, a);
    tl.to(id, {{ opacity: 0, duration: fout, ease: "power1.in" }}, b - fout);
  }}
  tl.fromTo("#strip", {{ x: 0 }}, {{ x: -1280, duration: T, ease: "none" }}, 0);
  tl.fromTo("#progress", {{ scaleX: 0 }}, {{ scaleX: 1, duration: T, ease: "none" }}, 0);
  tl.fromTo("#grain", {{ x: 0, y: 0 }}, {{ x: -40, y: -30, duration: T, ease: "none" }}, 0);
{chr(10).join("  " + x for x in tw)}
  tl.to("#brand", {{ opacity: 0, duration: 0.3 }}, END - 0.3);
  tl.fromTo("#sJ", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.5 }}, END);
  tl.fromTo("#j-brand", {{ opacity: 0, y: -20 }}, {{ opacity: 1, y: 0, duration: 0.5 }}, END + 0.3);
  tl.fromTo("#j-rule", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.7, ease: "power2.inOut" }}, END + 0.5);
  tl.fromTo("#j-cta", {{ y: 50, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.8, ease: "power3.out" }}, END + 0.7);
  tl.fromTo("#j-sub", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.6 }}, END + 1.6);
  tl.fromTo("#j-url", {{ opacity: 0, x: -40 }}, {{ opacity: 1, x: 0, duration: 0.6, ease: "power3.out" }}, END + 2.6);
  tl.fromTo("#j-tel", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.6 }}, END + 3.4);
  window.__timelines["main"] = tl;
</script>
</body></html>
"""
    (W / "index.html").write_text(doc, encoding="utf-8")
    if len(sys.argv) > 2 and sys.argv[2] == "--html-only":
        print("OK html:", W / "index.html", "total", total)
        return

    lint = R.run("npx --yes hyperframes lint", cwd=W)
    m = re.search(r"(\d+) error\(s\)", lint.stdout + lint.stderr)
    if not m or int(m.group(1)) > 0:
        R.fail("lint errors:\n" + (lint.stdout + lint.stderr)[-3000:])
    from tools.tool_registry import registry
    registry.discover()
    raw = P / "renders" / "vertical-raw.mp4"
    r = registry._tools["hyperframes_compose"].execute({"operation": "render_existing", "workspace_path": str(W), "output_path": str(raw), "quality": "high", "fps": 30})
    if not r.success or not raw.exists():
        R.fail("render: " + (r.error or "")[:1500])
    probe = json.loads(R.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height", "-of", "json", str(raw)]).stdout)
    v = [s for s in probe["streams"] if s["codec_type"] == "video"][0]
    if (v["width"], v["height"]) != (1080, 1920) or not any(s["codec_type"] == "audio" for s in probe["streams"]):
        R.fail(f"vertical render wrong shape or no audio: {probe['streams']}")
    D = R.REPO / "videos" / S["article"]
    D.mkdir(parents=True, exist_ok=True)
    out = D / "vertical.mp4"
    for crf in (24, 27, 30, 33):
        r = R.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p",
                   "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out)])
        if r.returncode:
            R.fail("compress: " + r.stderr[-500:])
        if out.stat().st_size < MAX_BYTES:
            break
    else:
        R.fail("vertical.mp4 still over 9.5 MB")
    # TikTok safe-zone check: caption scene, mid, end card
    mid = sentences[len(sentences) // 2]
    times = [sentences[1]["start"] + 1.0, (mid["start"] + mid["end"]) / 2, total - 2.0]
    chk = P / "review" / "vertical-check.png"
    chk.parent.mkdir(parents=True, exist_ok=True)
    tmp = []
    for i, tt in enumerate(times):
        f = chk.parent / f"vchk{i}.png"
        R.run(["ffmpeg", "-v", "error", "-y", "-ss", str(round(tt, 2)), "-i", str(out), "-frames:v", "1", "-vf",
               "drawbox=y=1450:w=iw:h=ih-1450:color=red@0.35:t=fill,drawbox=x=900:y=850:w=180:h=850:color=red@0.35:t=fill,scale=540:-1", str(f)])
        tmp.append(f)
    R.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp[0]), "-i", str(tmp[1]), "-i", str(tmp[2]), "-filter_complex", "hstack=inputs=3", str(chk)])
    print(json.dumps({"ok": True, "vertical": str(out), "mb": round(out.stat().st_size / 1048576, 2), "seconds": float(probe["format"]["duration"]),
                      "crf": crf, "check_image": str(chk)}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
