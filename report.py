"""
NetScan - HTML Report Generator
Produces a self-contained, dark-themed HTML report from scan results.
"""

import json
import os
from datetime import datetime
from typing import Optional
from scanner import ScanResult


# ---------------------------------------------------------------------------
# CSS / JS embedded in the report (no external deps)
# ---------------------------------------------------------------------------

_STYLE = """\
/* ── Reset & fonts ── */
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap');

:root{
  --bg:#0a0c10;
  --bg2:#10141c;
  --bg3:#161b26;
  --card:#1a2035;
  --card2:#1f2840;
  --border:#2a3550;
  --accent:#00d4ff;
  --accent2:#7c3aed;
  --success:#22c55e;
  --warning:#f59e0b;
  --danger:#ef4444;
  --text:#e2e8f0;
  --text2:#94a3b8;
  --text3:#64748b;
  --radius:12px;
  --radius-sm:8px;
  --shadow:0 4px 20px rgba(0,0,0,.5);
}

body{
  background:var(--bg);
  color:var(--text);
  font-family:'Inter',system-ui,sans-serif;
  font-size:14px;
  line-height:1.6;
  min-height:100vh;
}

/* ── Scrollbar ── */
::-webkit-scrollbar{width:6px;height:6px}
::-webkit-scrollbar-track{background:var(--bg2)}
::-webkit-scrollbar-thumb{background:var(--border);border-radius:3px}
::-webkit-scrollbar-thumb:hover{background:var(--accent)}

/* ── Header ── */
.header{
  background:linear-gradient(135deg,#0f1629 0%,#1a1040 50%,#0f1629 100%);
  border-bottom:1px solid var(--border);
  padding:40px 32px 32px;
  position:relative;
  overflow:hidden;
}
.header::before{
  content:'';
  position:absolute;inset:0;
  background:radial-gradient(ellipse 80% 60% at 50% -20%,rgba(0,212,255,.12),transparent);
  pointer-events:none;
}
.header-inner{max-width:1280px;margin:0 auto;position:relative}
.logo-row{display:flex;align-items:center;gap:14px;margin-bottom:16px}
.logo{
  width:48px;height:48px;
  background:linear-gradient(135deg,var(--accent),var(--accent2));
  border-radius:12px;
  display:flex;align-items:center;justify-content:center;
  font-size:22px;flex-shrink:0;
  box-shadow:0 0 20px rgba(0,212,255,.3);
}
.app-title{font-size:28px;font-weight:700;letter-spacing:-.5px}
.app-title span{
  background:linear-gradient(90deg,var(--accent),var(--accent2));
  -webkit-background-clip:text;-webkit-text-fill-color:transparent
}
.badge{
  display:inline-flex;align-items:center;gap:6px;
  background:rgba(0,212,255,.1);border:1px solid rgba(0,212,255,.25);
  color:var(--accent);border-radius:20px;padding:2px 10px;font-size:11px;font-weight:600;
  letter-spacing:.5px;text-transform:uppercase;margin-left:10px;
}
.subtitle{color:var(--text2);font-size:13px;margin-bottom:20px}
.meta-grid{
  display:grid;
  grid-template-columns:repeat(auto-fit,minmax(200px,1fr));
  gap:12px;margin-top:20px;
}
.meta-card{
  background:rgba(255,255,255,.04);border:1px solid var(--border);
  border-radius:var(--radius-sm);padding:12px 16px;
}
.meta-label{font-size:10px;text-transform:uppercase;letter-spacing:.8px;color:var(--text3);margin-bottom:4px}
.meta-value{font-family:'JetBrains Mono',monospace;font-size:13px;color:var(--accent);font-weight:600;word-break:break-all}

/* ── Layout ── */
.container{max-width:1280px;margin:0 auto;padding:28px 32px 60px}

/* ── Stats bar ── */
.stats-bar{
  display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:16px;margin-bottom:32px;
}
.stat-card{
  background:var(--card);border:1px solid var(--border);border-radius:var(--radius);
  padding:20px 24px;text-align:center;position:relative;overflow:hidden;
  transition:transform .2s,border-color .2s;
}
.stat-card:hover{transform:translateY(-3px);border-color:var(--accent)}
.stat-card::before{
  content:'';position:absolute;top:0;left:0;right:0;height:3px;
  background:linear-gradient(90deg,var(--accent),var(--accent2));
}
.stat-num{font-size:32px;font-weight:700;font-family:'JetBrains Mono',monospace;
  background:linear-gradient(135deg,var(--accent),var(--accent2));
  -webkit-background-clip:text;-webkit-text-fill-color:transparent;line-height:1.1}
.stat-label{color:var(--text2);font-size:12px;margin-top:4px;text-transform:uppercase;letter-spacing:.5px}

/* ── Filter bar ── */
.filter-bar{
  display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-bottom:24px;
}
.filter-bar input{
  flex:1;min-width:220px;
  background:var(--bg3);border:1px solid var(--border);
  color:var(--text);border-radius:var(--radius-sm);
  padding:10px 16px;font-size:13px;outline:none;
  transition:border-color .2s;
}
.filter-bar input:focus{border-color:var(--accent)}
.filter-bar input::placeholder{color:var(--text3)}
.btn{
  display:inline-flex;align-items:center;gap:6px;
  background:rgba(0,212,255,.1);border:1px solid rgba(0,212,255,.3);
  color:var(--accent);border-radius:var(--radius-sm);
  padding:9px 18px;font-size:13px;font-weight:600;cursor:pointer;
  transition:all .2s;text-decoration:none;
}
.btn:hover{background:rgba(0,212,255,.2);border-color:var(--accent)}
.btn.danger{
  background:rgba(239,68,68,.1);border-color:rgba(239,68,68,.3);color:var(--danger);
}
.btn.danger:hover{background:rgba(239,68,68,.2)}

/* ── Host cards ── */
.host-card{
  background:var(--card);border:1px solid var(--border);border-radius:var(--radius);
  margin-bottom:20px;overflow:hidden;
  transition:border-color .2s,box-shadow .2s;
}
.host-card:hover{border-color:var(--accent);box-shadow:0 0 0 1px rgba(0,212,255,.12)}

.host-header{
  display:flex;align-items:center;gap:14px;padding:18px 22px;
  cursor:pointer;user-select:none;
  background:var(--card2);
  transition:background .2s;
}
.host-header:hover{background:#232d42}
.host-indicator{
  width:10px;height:10px;border-radius:50%;flex-shrink:0;
  box-shadow:0 0 6px currentColor;
}
.indicator-up{color:var(--success)}
.indicator-down{color:var(--danger)}
.host-ip{
  font-family:'JetBrains Mono',monospace;font-size:16px;font-weight:700;
  color:var(--text);
}
.host-name{font-size:12px;color:var(--text3);font-family:'JetBrains Mono',monospace;margin-left:4px}
.host-tags{display:flex;gap:6px;flex-wrap:wrap;flex:1}
.tag{
  font-size:10px;font-weight:600;text-transform:uppercase;letter-spacing:.5px;
  border-radius:4px;padding:2px 8px;
}
.tag-up{background:rgba(34,197,94,.15);color:var(--success);border:1px solid rgba(34,197,94,.3)}
.tag-down{background:rgba(239,68,68,.15);color:var(--danger);border:1px solid rgba(239,68,68,.3)}
.tag-os{background:rgba(124,58,237,.15);color:#a78bfa;border:1px solid rgba(124,58,237,.3)}
.tag-filtered{background:rgba(245,158,11,.15);color:var(--warning);border:1px solid rgba(245,158,11,.3)}
.chevron{color:var(--text3);transition:transform .3s;font-size:16px;margin-left:auto;flex-shrink:0}
.chevron.open{transform:rotate(180deg)}

/* ── Host body ── */
.host-body{padding:20px 22px;display:none}
.host-body.open{display:block}

/* ── OS section ── */
.section-title{
  font-size:11px;text-transform:uppercase;letter-spacing:1px;
  color:var(--text3);font-weight:600;margin-bottom:10px;margin-top:20px;
}
.section-title:first-child{margin-top:0}
.os-table{width:100%;border-collapse:collapse;margin-bottom:4px}
.os-table th,.os-table td{padding:8px 12px;text-align:left;border-bottom:1px solid var(--border)}
.os-table th{font-size:10px;text-transform:uppercase;letter-spacing:.6px;color:var(--text3);background:var(--bg3)}
.os-table tr:last-child td{border-bottom:none}
.accuracy-bar{display:flex;align-items:center;gap:8px}
.accuracy-fill{
  height:6px;border-radius:3px;min-width:4px;max-width:120px;
  background:linear-gradient(90deg,var(--accent2),var(--accent));
}
.accuracy-text{font-size:11px;color:var(--text2);font-family:'JetBrains Mono',monospace}

/* ── Ports table ── */
.ports-table{width:100%;border-collapse:collapse}
.ports-table th{
  padding:9px 14px;text-align:left;font-size:10px;text-transform:uppercase;
  letter-spacing:.6px;color:var(--text3);background:var(--bg3);border-bottom:1px solid var(--border);
}
.ports-table td{
  padding:10px 14px;border-bottom:1px solid rgba(42,53,80,.5);
  font-size:13px;vertical-align:top;
}
.ports-table tr:last-child td{border-bottom:none}
.ports-table tr:hover td{background:rgba(255,255,255,.025)}
.port-num{
  font-family:'JetBrains Mono',monospace;font-weight:600;color:var(--accent);
}
.state-open{color:var(--success);font-weight:600}
.state-closed{color:var(--danger)}
.state-filtered{color:var(--warning)}
.svc-name{color:var(--text);font-weight:500}
.svc-ver{color:var(--text2);font-size:12px;font-family:'JetBrains Mono',monospace}
.cpe{font-size:11px;color:var(--text3);font-family:'JetBrains Mono',monospace}

/* ── Script output ── */
.script-block{
  background:var(--bg);border:1px solid var(--border);border-radius:6px;
  padding:10px 12px;margin-top:6px;font-family:'JetBrains Mono',monospace;
  font-size:11px;color:var(--text2);white-space:pre-wrap;word-break:break-all;
  max-height:160px;overflow-y:auto;
}

/* ── No results ── */
.no-results{
  text-align:center;padding:60px 20px;color:var(--text3);
}
.no-results .icon{font-size:48px;margin-bottom:12px}
.no-results p{font-size:14px}

/* ── Footer ── */
.footer{
  text-align:center;padding:24px;
  border-top:1px solid var(--border);
  color:var(--text3);font-size:12px;margin-top:40px;
}
.footer a{color:var(--accent);text-decoration:none}

/* ── Responsive ── */
@media(max-width:768px){
  .container,.header{padding-left:16px;padding-right:16px}
  .stats-bar{grid-template-columns:repeat(2,1fr)}
  .meta-grid{grid-template-columns:1fr 1fr}
  .ports-table{display:block;overflow-x:auto}
}
"""

_SCRIPT = """\
function toggleHost(id){
  var body=document.getElementById('body-'+id);
  var chev=document.getElementById('chev-'+id);
  body.classList.toggle('open');
  chev.classList.toggle('open');
}

function filterHosts(){
  var q=document.getElementById('search').value.toLowerCase();
  document.querySelectorAll('.host-card').forEach(function(card){
    var txt=card.getAttribute('data-search')||'';
    card.style.display=txt.includes(q)?'':'none';
  });
  updateVisible();
}

function showAll(){
  document.querySelectorAll('.host-card').forEach(function(c){c.style.display=''});
  document.getElementById('search').value='';
  updateVisible();
}

function showOnlyOpen(){
  document.getElementById('search').value='';
  document.querySelectorAll('.host-card').forEach(function(c){
    var state=c.getAttribute('data-state')||'';
    c.style.display=(state==='up')?'':'none';
  });
  updateVisible();
}

function expandAll(){
  document.querySelectorAll('.host-body').forEach(function(b){b.classList.add('open')});
  document.querySelectorAll('.chevron').forEach(function(c){c.classList.add('open')});
}

function collapseAll(){
  document.querySelectorAll('.host-body').forEach(function(b){b.classList.remove('open')});
  document.querySelectorAll('.chevron').forEach(function(c){c.classList.remove('open')});
}

function updateVisible(){
  var visible=document.querySelectorAll('.host-card:not([style*="none"])').length;
  var el=document.getElementById('visible-count');
  if(el) el.textContent=visible;
}

document.addEventListener('DOMContentLoaded',function(){
  document.getElementById('search').addEventListener('input',filterHosts);
  updateVisible();
});
"""


class HTMLReportGenerator:
    """Generates a self-contained HTML scan report."""

    def __init__(self, results: list[ScanResult], scan_meta: dict):
        self.results = results
        self.meta = scan_meta

    # ------------------------------------------------------------------
    # Public
    # ------------------------------------------------------------------

    def save(self, output_path: str) -> str:
        html = self._build_html()
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as fh:
            fh.write(html)
        return output_path

    # ------------------------------------------------------------------
    # Private builders
    # ------------------------------------------------------------------

    def _build_html(self) -> str:
        total_hosts = len(self.results)
        hosts_up = sum(1 for r in self.results if r.state == "up")
        total_open_ports = sum(
            len([p for p in r.ports if p["state"] == "open"]) for r in self.results
        )
        hosts_with_os = sum(1 for r in self.results if r.os_matches)

        stats_html = self._stats_bar(total_hosts, hosts_up, total_open_ports, hosts_with_os)
        meta_html = self._meta_grid()
        hosts_html = "\n".join(self._host_card(r, i) for i, r in enumerate(self.results))

        return f"""\
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1.0"/>
<title>NetScan Report – {self.meta.get('target','')}</title>
<style>{_STYLE}</style>
</head>
<body>

<header class="header">
  <div class="header-inner">
    <div class="logo-row">
      <div class="logo">🛡️</div>
      <div>
        <div class="app-title"><span>Net</span>Scan <span class="badge">v1.0</span></div>
        <div class="subtitle">Network Mapping &amp; Port Analysis Report</div>
      </div>
    </div>
    {meta_html}
  </div>
</header>

<div class="container">
  {stats_html}

  <div class="filter-bar">
    <input type="text" id="search" placeholder="🔍  Filter by IP, hostname, OS, port, service…"/>
    <button class="btn" onclick="showOnlyOpen()">⬆ Hosts Up</button>
    <button class="btn" onclick="showAll()">⟳ Show All</button>
    <button class="btn" onclick="expandAll()">⤢ Expand All</button>
    <button class="btn danger" onclick="collapseAll()">⤡ Collapse All</button>
    <span style="color:var(--text3);font-size:13px;margin-left:4px">
      Showing <b id="visible-count">{total_hosts}</b> of {total_hosts} host(s)
    </span>
  </div>

  <div id="hosts-container">
{hosts_html if hosts_html else self._no_results()}
  </div>

  <footer class="footer">
    Generated by <strong>NetScan</strong> &mdash;
    {datetime.now().strftime("%Y-%m-%d %H:%M:%S")} &mdash;
    <a href="https://github.com/nmap/nmap" target="_blank">Powered by Nmap</a>
  </footer>
</div>

<script>{_SCRIPT}</script>
</body>
</html>"""

    def _meta_grid(self) -> str:
        nmap_ver = ".".join(str(v) for v in (self.meta.get("nmap_version") or ("?", "?")))
        items = [
            ("Target", self.meta.get("target", "—")),
            ("Profile", f"{self.meta.get('profile','—')} — {self.meta.get('profile_description','')}" ),
            ("Command", self.meta.get("command", "—")),
            ("Scan Time", self.meta.get("scan_start", "—")),
            ("Nmap Version", nmap_ver),
        ]
        cards = "".join(
            f'<div class="meta-card"><div class="meta-label">{label}</div>'
            f'<div class="meta-value">{value}</div></div>'
            for label, value in items
        )
        return f'<div class="meta-grid">{cards}</div>'

    def _stats_bar(self, total, up, open_ports, os_det) -> str:
        down = total - up
        items = [
            ("🖥️", str(total), "Total Hosts"),
            ("🟢", str(up), "Hosts Up"),
            ("🔴", str(down), "Hosts Down"),
            ("🔓", str(open_ports), "Open Ports"),
            ("💻", str(os_det), "OS Detected"),
        ]
        cards = "".join(
            f'<div class="stat-card"><div class="stat-num">{num}</div><div class="stat-label">{icon} {lbl}</div></div>'
            for icon, num, lbl in items
        )
        return f'<div class="stats-bar">{cards}</div>'

    def _host_card(self, sr: ScanResult, idx: int) -> str:
        cid = f"host-{idx}"
        indicator_cls = "indicator-up" if sr.state == "up" else "indicator-down"
        state_tag_cls = "tag-up" if sr.state == "up" else "tag-down"

        tags = f'<span class="tag {state_tag_cls}">{sr.state.upper()}</span>'
        if sr.os_matches:
            fam = sr.os_matches[0].get("osfamily", "")
            os_label = fam if fam else sr.os_matches[0]["name"][:20]
            tags += f'<span class="tag tag-os">{os_label}</span>'
        open_count = len([p for p in sr.ports if p["state"] == "open"])
        if open_count:
            tags += f'<span class="tag tag-filtered">{open_count} open port{"s" if open_count!=1 else ""}</span>'

        hostname_span = f'<span class="host-name">/ {sr.hostname}</span>' if sr.hostname else ""

        # Search data attribute
        search_data = " ".join([
            sr.host,
            sr.hostname,
            sr.state,
            " ".join(m["name"] for m in sr.os_matches),
            " ".join(str(p["port"]) for p in sr.ports),
            " ".join(p["service"] for p in sr.ports),
            " ".join(p["product"] for p in sr.ports),
        ]).lower()

        body_html = self._host_body(sr)

        return f"""\
<div class="host-card" data-search="{search_data}" data-state="{sr.state}">
  <div class="host-header" onclick="toggleHost('{cid}')">
    <div class="host-indicator {indicator_cls}" style="background:currentColor;width:10px;height:10px;border-radius:50%;flex-shrink:0"></div>
    <span class="host-ip">{sr.host}</span>{hostname_span}
    <div class="host-tags">{tags}</div>
    <div class="chevron" id="chev-{cid}">▼</div>
  </div>
  <div class="host-body" id="body-{cid}">
    {body_html}
  </div>
</div>"""

    def _host_body(self, sr: ScanResult) -> str:
        sections = []

        # OS
        if sr.os_matches:
            rows = ""
            for m in sr.os_matches[:5]:
                acc = int(m.get("accuracy", "0"))
                bar_w = max(4, int(acc * 1.2))
                rows += f"""\
<tr>
  <td>{m['name']}</td>
  <td>{m.get('osfamily','')} {m.get('osgen','')}</td>
  <td>
    <div class="accuracy-bar">
      <div class="accuracy-fill" style="width:{bar_w}px"></div>
      <span class="accuracy-text">{acc}%</span>
    </div>
  </td>
</tr>"""
            sections.append(f"""\
<div class="section-title">Operating System Detection</div>
<table class="os-table">
  <thead><tr><th>Name</th><th>Family / Gen</th><th>Accuracy</th></tr></thead>
  <tbody>{rows}</tbody>
</table>""")

        # Ports
        if sr.ports:
            rows = ""
            for p in sr.ports:
                state_cls = {
                    "open": "state-open",
                    "closed": "state-closed",
                    "filtered": "state-filtered",
                }.get(p["state"], "")

                ver_str = f"{p['product']} {p['version']}".strip()
                ver_html = f'<div class="svc-ver">{ver_str}</div>' if ver_str else ""
                ei_html = f'<div class="svc-ver">{p["extrainfo"]}</div>' if p.get("extrainfo") else ""
                cpe_html = f'<div class="cpe">{p["cpe"]}</div>' if p.get("cpe") else ""

                # Script output
                script_html = ""
                if p.get("script"):
                    for sname, sout in p["script"].items():
                        script_html += f'<details style="margin-top:6px"><summary style="cursor:pointer;color:var(--accent);font-size:11px">📜 {sname}</summary><div class="script-block">{sout}</div></details>'

                rows += f"""\
<tr>
  <td><span class="port-num">{p['port']}/{p['proto']}</span></td>
  <td><span class="{state_cls}">{p['state']}</span></td>
  <td><span class="svc-name">{p['service']}</span></td>
  <td>{ver_html}{ei_html}{cpe_html}{script_html}</td>
</tr>"""

            sections.append(f"""\
<div class="section-title">Ports &amp; Services</div>
<table class="ports-table">
  <thead><tr><th>Port/Proto</th><th>State</th><th>Service</th><th>Version / Details</th></tr></thead>
  <tbody>{rows}</tbody>
</table>""")

        if not sections:
            sections.append('<p style="color:var(--text3)">No detailed information available for this host.</p>')

        return "".join(sections)

    def _no_results(self) -> str:
        return """\
<div class="no-results">
  <div class="icon">🔍</div>
  <p>No hosts found in this scan.</p>
</div>"""
