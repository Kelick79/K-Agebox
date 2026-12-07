"""앱 소개 HTML 생성기. 릴리스(빌드)마다 build.bat가 부릅니다.

version.py의 버전, CHANGELOG.md의 해당 버전 단락, assets/agebox.png 아이콘, docs/screens/*.png 화면을
한 파일 안에 넣어(base64) 어디서나 열리는 HTML 하나를 만듭니다.
실행: python make_intro.py [출력폴더]   (기본: dist)
"""
from __future__ import annotations

import base64
import datetime as dt
import html
import re
import sys
from pathlib import Path

from version import AUTHOR, __version__ as VER
from i18n import LANGUAGES

ROOT = Path(__file__).resolve().parent


def b64(p: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()


def changelog_section(ver: str) -> tuple[str, list[str]]:
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    m = re.search(rf"^## v{re.escape(ver)}(.*?)$(.*?)(?=^## |\Z)", text, re.S | re.M)
    if not m:
        return "", []
    head = m.group(1).strip()
    items = [html.escape(l[2:].strip()) for l in m.group(2).splitlines() if l.startswith("- ")]
    items = [re.sub(r"`([^`]+)`", r"<code>\1</code>", i) for i in items]
    return head, items


def screen(name: str, caption: str) -> str:
    p = ROOT / "docs" / "screens" / name
    if not p.is_file():
        return ""
    return f'<figure class="shot"><img src="{b64(p)}" alt="{caption}"><figcaption>{caption}</figcaption></figure>'


def build(out_dir: Path) -> Path:
    icon = b64(ROOT / "assets" / "agebox.png")
    head, items = changelog_section(VER)
    today = dt.date.today().isoformat()
    changes = "".join(f"<li>{i}</li>" for i in items) or "<li>변경 기록이 없습니다.</li>"
    langs = "".join(f'<div class="lang{" def" if c == "en" else ""}"><b>{html.escape(n)}</b>'
                    f'<span>{c}{" · 기본" if c == "en" else ""}</span></div>' for c, n in LANGUAGES.items())

    page = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="author" content="{AUTHOR}">
<title>agebox v{VER} 소개</title>
<link rel="icon" href="{icon}">
<style>
  :root {{
    --bg:#F3F2EE; --card:#fff; --ink:#161A22; --muted:#686C75; --line:#DDDCD6;
    --brass:#A8762A; --brass2:#D6A74F; --gun:#1A2030; --gun2:#0E121B;
  }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--ink);
         font-family:Pretendard,"Malgun Gothic","Apple SD Gothic Neo",system-ui,sans-serif; line-height:1.65; }}
  a {{ color:var(--brass); }}
  code {{ font-family:Consolas,"D2Coding",monospace; background:#ECEAE3; padding:1px 6px; border-radius:5px; font-size:.92em; }}
  .wrap {{ max-width:1080px; margin:0 auto; padding:0 28px; }}
  header.hero {{ background:radial-gradient(1200px 500px at 80% -10%, #2A3550 0%, var(--gun) 45%, var(--gun2) 100%);
                color:#EDEDE9; padding:56px 0 64px; border-bottom:4px solid var(--brass); }}
  .hero .top {{ display:flex; align-items:center; gap:22px; }}
  .hero img.icon {{ width:96px; height:96px; filter:drop-shadow(0 10px 24px rgba(0,0,0,.45)); }}
  .hero h1 {{ margin:0; font-size:44px; letter-spacing:-.5px; }}
  .badge {{ display:inline-block; margin-left:10px; padding:3px 10px; border-radius:999px; font-size:14px;
           vertical-align:middle; background:var(--brass2); color:#1A1408; font-weight:700; }}
  .hero p.lead {{ font-size:20px; margin:14px 0 0; color:#D9DBE0; max-width:760px; }}
  .meta {{ margin-top:10px; color:#9EA3AE; font-size:13px; }}
  .tiles {{ display:grid; grid-template-columns:repeat(4,1fr); gap:14px; margin-top:34px; }}
  .tile {{ background:rgba(255,255,255,.06); border:1px solid rgba(214,167,79,.35); border-radius:14px; padding:16px 18px; }}
  .tile b {{ display:block; font-size:24px; color:var(--brass2); }}
  .tile span {{ font-size:13px; color:#C3C7CF; }}
  section {{ padding:48px 0 8px; }}
  h2 {{ font-size:26px; margin:0 0 6px; }}
  h2 + p.sub {{ margin:0 0 22px; color:var(--muted); }}
  .shots {{ display:grid; grid-template-columns:1fr 1fr; gap:20px; }}
  .shots.small {{ grid-template-columns:1fr 1fr; margin-top:20px; align-items:start; }}
  .shots.small figure.shot img {{ max-width:340px; margin:0 auto; }}
  figure.shot {{ margin:0; background:var(--card); border:1px solid var(--line); border-radius:14px; padding:12px;
                box-shadow:0 8px 24px rgba(20,24,33,.06); }}
  figure.shot img {{ width:100%; display:block; border-radius:8px; }}
  figcaption {{ font-size:13px; color:var(--muted); margin-top:8px; text-align:center; }}
  .cards {{ display:grid; grid-template-columns:repeat(3,1fr); gap:16px; }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:14px; padding:20px; }}
  .card h3 {{ margin:0 0 6px; font-size:17px; }}
  .card h3::before {{ content:""; display:inline-block; width:10px; height:10px; border-radius:3px; background:var(--brass);
                     margin-right:8px; vertical-align:middle; }}
  .card p {{ margin:0; color:var(--muted); font-size:14.5px; }}
  ol.steps {{ counter-reset:s; list-style:none; padding:0; display:grid; gap:12px; }}
  ol.steps li {{ counter-increment:s; background:var(--card); border:1px solid var(--line); border-radius:14px;
                padding:16px 18px 16px 64px; position:relative; }}
  ol.steps li::before {{ content:counter(s); position:absolute; left:18px; top:14px; width:32px; height:32px; border-radius:50%;
                        background:var(--gun); color:var(--brass2); font-weight:700; display:grid; place-items:center; }}
  table {{ width:100%; border-collapse:collapse; background:var(--card); border:1px solid var(--line); border-radius:14px; overflow:hidden; }}
  th, td {{ padding:11px 16px; text-align:left; border-bottom:1px solid var(--line); font-size:14.5px; }}
  th {{ background:#ECEAE3; font-weight:700; }}
  td.n {{ text-align:right; font-variant-numeric:tabular-nums; }}
  .note {{ background:#FBF4E4; border:1px solid #E9D3A2; border-radius:14px; padding:16px 20px; }}
  .note li {{ margin:4px 0; }}
  pre {{ background:var(--gun2); color:#E3E6EC; padding:16px 18px; border-radius:12px; overflow:auto; font-size:14px; }}
  ul.log li {{ margin:6px 0; }}
  .langs {{ display:grid; grid-template-columns:repeat(5,1fr); gap:10px; }}
  .lang {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:12px 14px; }}
  .lang b {{ display:block; font-size:16px; font-family:"Segoe UI","Malgun Gothic","Yu Gothic UI","Microsoft YaHei UI","Microsoft JhengHei UI",system-ui,sans-serif; }}
  .lang span {{ font-size:12px; color:var(--muted); font-family:Consolas,monospace; }}
  .lang.def {{ border-color:var(--brass); box-shadow:inset 0 0 0 1px var(--brass); }}
  footer {{ margin-top:56px; padding:26px 0 40px; border-top:1px solid var(--line); color:var(--muted); font-size:13px; }}
  @media (max-width:820px) {{ .tiles, .cards, .shots, .shots.small {{ grid-template-columns:1fr 1fr; }} .langs {{ grid-template-columns:repeat(3,1fr); }} }}
  @media (max-width:560px) {{ .tiles, .cards, .shots, .shots.small {{ grid-template-columns:1fr; }} .hero h1 {{ font-size:34px; }} }}
</style>
</head>
<body>
<header class="hero">
  <div class="wrap">
    <div class="top">
      <img class="icon" src="{icon}" alt="agebox 아이콘">
      <div>
        <h1>agebox <span class="badge">v{VER}</span></h1>
        <div class="meta">Windows용 · 만든 사람 {AUTHOR} · {today}</div>
      </div>
    </div>
    <p class="lead">파일과 폴더를 암호로 봉인하는 타임캡슐입니다. 내용은 물론 <b>원래 이름과 폴더 구조까지</b> 숨기고, 끌어다 놓기 한 번으로 잠그고 풉니다.</p>
    <div class="tiles">
      <div class="tile"><b>이름까지</b><span>밖에서는 무작위 이름의 파일 하나만 보입니다</span></div>
      <div class="tile"><b>{len(LANGUAGES)}개 언어</b><span>처음엔 Windows 언어, 없으면 영어로 뜹니다</span></div>
      <div class="tile"><b>1GB 5초</b><span>압축 안 되는 1GB 잠그기 (실측)</span></div>
      <div class="tile"><b>exe 하나</b><span>설치 없이 어디로 옮겨도 동작</span></div>
    </div>
  </div>
</header>

<main class="wrap">
  <section>
    <h2>화면</h2>
    <p class="sub">Windows의 밝은/어두운 설정을 따라 자동으로 바뀝니다.</p>
    <div class="shots">
      {screen("main-light.png", "밝은 테마")}
      {screen("main-dark.png", "어두운 테마")}
    </div>
    <div class="shots small">
      {screen("password-dark.png", "잠글 때 암호를 두 번 입력합니다")}
      {screen("wrong-password.png", "암호가 틀리면 거부하고 아무것도 남기지 않습니다")}
    </div>
  </section>

  <section>
    <h2>무엇을 해 주나요</h2>
    <p class="sub">압축률보다 속도와 "밖에서 못 보게 하기"에 맞췄습니다.</p>
    <div class="cards">
      <div class="card"><h3>이름까지 숨김</h3><p>결과 파일은 <code>k3v9q2xw7m.age</code>처럼 무작위 이름입니다. 원래 파일 이름, 폴더 구조, 개별 크기는 암호 안에만 있습니다.</p></div>
      <div class="card"><h3>검증된 암호화</h3><p>암호화를 직접 만들지 않았습니다. 공식 age(v1.3.1, scrypt 암호 모드)를 그대로 씁니다.</p></div>
      <div class="card"><h3>빠르고 가벼움</h3><p>묶기, 압축, 암호화가 한 줄로 흘러가서(스트리밍) 수십 GB도 메모리 약 300MB로 처리합니다.</p></div>
      <div class="card"><h3>안전한 실패</h3><p>암호가 틀리거나 파일이 변조되면 거부하고, 반쯤 풀린 파일도 남기지 않습니다.</p></div>
      <div class="card"><h3>덮어쓰지 않음</h3><p>같은 이름이 이미 있으면 <code>(1)</code>을 붙여 복원합니다. 원본은 그대로 둡니다.</p></div>
      <div class="card"><h3>잠김 없는 형식</h3><p>표준 age 파일이라 이 도구가 없어도 공식 age와 zstd, tar로 풀 수 있습니다.</p></div>
    </div>
  </section>

  <section>
    <h2>화면 언어</h2>
    <p class="sub">처음에는 Windows 표시 언어를 따라가고, 지원하지 않는 언어이거나 알아내지 못하면 영어로 띄웁니다. 창 오른쪽 위 목록에서 바꾸면 다음 실행에도 기억합니다.</p>
    <div class="langs">{langs}</div>
    <div class="shots" style="grid-template-columns:1fr;margin-top:16px">
      {screen("languages.png", "English · 日本語 · 简体中文 · Deutsch 화면 (리눅스에서 그린 예시라 Windows 글꼴과 조금 다릅니다)")}
    </div>
    <div class="note" style="margin-top:16px">
      <ul>
        <li><b>한글 같은 비영어 암호도 안심</b>: 같은 글자가 입력기에 따라 다른 바이트로 들어와도 같은 암호로 취급하도록 암호를 유니코드 NFC로 맞춰서 넘깁니다. 영문 암호는 그대로이고, 예전 파일도 그대로 열립니다.</li>
        <li>오른쪽에서 왼쪽으로 쓰는 언어(아랍어, 히브리어)는 화면 배치가 깨져서 넣지 않았습니다.</li>
        <li>명령줄 <code>agebox-cli</code>의 메시지도 같은 언어를 따르고, <code>AGEBOX_LANG=ja</code>처럼 바꿀 수 있습니다.</li>
      </ul>
    </div>
  </section>

  <section>
    <h2>암호 입력 실수 막기</h2>
    <p class="sub">잠근 뒤에 암호가 틀리면 아무도 열 수 없으니, 입력하는 순간에 알려 줍니다.</p>
    <div class="cards">
      <div class="card"><h3>Caps Lock 표시</h3><p>대문자 고정이 켜져 있으면 암호 칸 아래에 바로 뜹니다.</p></div>
      <div class="card"><h3>한/영 상태 표시</h3><p>한글·일본어·중국어 입력 모드나 러시아어 같은 비라틴 자판이면 알려 줍니다.</p></div>
      <div class="card"><h3>두 번 입력, 바로 확인</h3><p>잠글 때 두 칸이 같은지 입력하는 동안 보여 주고, 같아질 때까지 잠그지 않습니다.</p></div>
    </div>
    <div class="shots" style="grid-template-columns:1fr;margin-top:16px">
      {screen("password-warnings.png", "두 암호가 다를 때(왼쪽)와 같을 때(오른쪽). Caps Lock과 한글 모드 표시, 영어 외 글자 안내")}
    </div>
  </section>

  <section>
    <h2>쓰는 법</h2>
    <p class="sub">설치가 필요 없습니다. <code>agebox.exe</code>를 원하는 곳에 두고 실행하세요.</p>
    <ol class="steps">
      <li><b>잠그기</b>: 파일이나 폴더를 창(또는 exe 아이콘) 위에 끌어다 놓고, 암호를 두 번 입력합니다. 원본 옆에 무작위 이름의 <code>.age</code> 파일이 생깁니다. 여러 개를 한 번에 놓으면 한 파일로 묶입니다.</li>
      <li><b>풀기</b>: <code>.age</code> 파일을 끌어다 놓고 암호를 입력합니다. 같은 위치에 원래 이름으로 복원됩니다.</li>
      <li><b>버튼으로</b>: 아래의 "파일 잠그기 · 폴더 잠그기 · 풀기" 버튼으로 골라도 됩니다.</li>
      <li><b>탐색기 메뉴</b>: <code>agebox.exe</code> 바로가기를 <code>shell:sendto</code> 폴더에 넣으면 우클릭 → 보내기 → agebox 로 쓸 수 있습니다.</li>
    </ol>
  </section>

  <section>
    <h2>속도</h2>
    <p class="sub">2026-12-03 이 버전의 exe로 Windows 11 PC에서 잰 값입니다. PC마다 다를 수 있습니다.</p>
    <table>
      <tr><th>데이터</th><th>잠그기</th><th>풀기</th></tr>
      <tr><td>작은 폴더 (5MB)</td><td class="n">약 2초</td><td class="n">약 2초</td></tr>
      <tr><td>압축 안 되는 500MB</td><td class="n">5.3초</td><td class="n">3.2초</td></tr>
      <tr><td>압축 안 되는 1GB</td><td class="n">5.1초</td><td class="n">8.2초</td></tr>
    </table>
    <p class="sub" style="margin-top:10px">작업마다 약 0.6초는 age가 암호를 키로 바꾸는 시간입니다. 무차별 대입을 어렵게 하려고 일부러 느리게 만든 단계입니다.</p>
  </section>

  <section>
    <h2>알아둘 점</h2>
    <div class="note">
      <ul>
        <li><b>암호를 잊으면 누구도 복구할 수 없습니다.</b> 단어 4개 이상을 이은 긴 암호를 권합니다.</li>
        <li>밖에서 보이는 것은 대략의 전체 크기, 파일 날짜, age 파일이라는 사실뿐입니다. 이름이 무작위라 본인도 구분이 어려우니 메모로 관리하거나 <code>agebox-cli l 파일.age</code>로 안의 목록을 확인하세요.</li>
        <li>잠근 뒤 원본은 그대로 남습니다. 필요하면 직접 지우세요.</li>
      </ul>
    </div>
  </section>

  <section>
    <h2>이 도구 없이 푸는 법</h2>
    <p class="sub">공식 age 1.x, zstd, tar만 있으면 됩니다.</p>
<pre>age -d -o 파일.tar.zst k3v9q2xw7m.age      (암호 입력)
zstd -d 파일.tar.zst
tar xf 파일.tar</pre>
  </section>

  <section>
    <h2>v{VER}에서 달라진 점 <span style="font-size:15px;color:var(--muted);font-weight:400">{html.escape(head)}</span></h2>
    <ul class="log">{changes}</ul>
  </section>

  <footer>
    agebox v{VER} · 만든 사람 {AUTHOR} · MIT License · 암호화: <a href="https://github.com/FiloSottile/age" target="_blank" rel="noopener">age</a> (BSD-3-Clause) · 압축: zstd
  </footer>
</main>
</body>
</html>
"""
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"agebox-소개-v{VER}.html"
    out.write_text(page, encoding="utf-8")
    print(out)
    return out


if __name__ == "__main__":
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist")
