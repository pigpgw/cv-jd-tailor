// Fixed portfolio layout: a compact header, then either one page per case, or (with [[projects]]) project
// sections like the original portfolio: intro, 주요 기여 및 역할, then that project's cases in flow. Page limit in build.py.
// Fixed portfolio layout. Do not edit per application: write 박건우_포트폴리오.toml instead.
// Content strings are plain text; only *...* (bold) is interpreted. Image paths are repo-root paths ("/.cache/notion-images/...").

#let accent = rgb("2156d9")
#let primary = rgb("1a2433")
#let muted = rgb("687582")
#let border = rgb("d7dfe4")

#let opt(d, key) = {
  let v = d.at(key, default: none)
  if v == "" or v == () { none } else { v }
}

#let rich(s) = {
  for (i, part) in s.split("*").enumerate() {
    if calc.odd(i) { strong(part) } else { text(part) }
  }
}

#let bullets(items) = list(..items.map(rich))

#let heading-block(title, color: primary) = block(above: 11pt, below: 6pt, sticky: true, text(fill: color, weight: "bold", size: 10.5pt, title))

#let metrics(rows) = table(
  columns: (1.4fr, 1fr, 1fr, 2fr),
  stroke: none,
  inset: 5pt,
  fill: (_, y) => if y == 0 { rgb("eef2fa") },
  table.header(..("지표", "전", "후", "측정 조건").map(h => text(size: 8.5pt, weight: "bold", fill: primary, h))),
  ..rows.map(m => (
    text(size: 8.5pt, m.name),
    text(size: 8.5pt, m.before),
    text(size: 8.5pt, weight: "bold", fill: accent, m.after),
    text(size: 8pt, fill: muted, m.condition),
  )).flatten(),
)

#let codeblock(c) = block(width: 100%, inset: 7pt, fill: rgb("f6f8fa"), radius: 3pt, breakable: false)[
  #set text(font: "DejaVu Sans Mono", size: 8pt)
  #set par(leading: 0.4em)
  #if opt(c, "caption") != none { text(font: "Noto Sans KR", size: 8pt, fill: muted, c.caption + if opt(c, "reconstructed") == true { " · 재구성 코드" } else { "" }); v(2pt) }
  #raw(c.source, lang: c.at("lang", default: none), block: true)
]

#let figure-block(img) = block(above: 14pt, below: 6pt, breakable: false, width: 100%)[
  #align(center, image(img.path, width: 100%, height: 64mm, fit: "contain"))
  #if opt(img, "caption") != none { align(center, text(size: 8pt, fill: muted, img.caption)) }
]

// one labeled row per story part: label on the left, 1-3 short bullets on the right
// thin rule + room between 문제·판단·구현 so the three parts read as separate blocks
#let row(label, items) = block(above: 14pt, inset: (top: 12pt), stroke: (top: 0.5pt + rgb("e3e8f0")), breakable: false, width: 100%,
  grid(columns: (14mm, 1fr), column-gutter: 6pt,
  text(size: 9.5pt, weight: "bold", fill: accent, label), block({ set par(leading: 0.62em); list(spacing: 11pt, ..items.map(rich)) })))

#let case(c, n, total, flow: false) = {
  // title, meta, context and result move together so a case never starts with its title alone at a page end
  block(above: if flow { 30pt } else { 0pt }, breakable: false, width: 100%, {
  if flow { block(below: 0pt, text(size: 12.5pt, weight: "bold", fill: primary, c.title)) } else {
  if n > 1 { pagebreak() }
  text(size: 8.5pt, fill: primary, weight: "bold")[CASE #if n < 10 [0]#str(n) #h(8pt) #c.label]
  v(4pt)
  text(size: 15pt, weight: "bold", fill: primary, c.title)
  }
  v(7pt)
  text(size: 8.5pt, fill: muted)[#c.period]
  // inside a project the stack is listed once on the project, not again on each case
  if not flow and opt(c, "stack") != none { linebreak(); text(size: 8.5pt, fill: muted, c.stack) }
  if opt(c, "context") != none { block(above: 9pt, text(size: 9.5pt, fill: muted, rich(c.context))) }
  // result first: the reader sees the outcome before the detail
  block(above: 12pt, width: 100%, breakable: false, inset: (x: 12pt, y: 10pt), fill: accent.lighten(92%), radius: 3pt)[
    #text(weight: "bold", fill: accent, size: 10.5pt)[결과]
    #v(2pt)
    #if opt(c, "metrics") != none { metrics(c.metrics); v(4pt) }
    #bullets(c.result)
  ]
  })
  // picture right after the outcome: readers skim the visual before the text
  // two pictures = before/after: show them side by side
  let imgs = c.at("images", default: ())
  if imgs.len() == 2 {
    block(above: 14pt, below: 6pt, breakable: false, grid(columns: (1fr, 1fr), column-gutter: 10pt, ..imgs.map(img => [
      #align(center, image(img.path, width: 100%, height: 80mm, fit: "contain"))
      #if opt(img, "caption") != none { align(center, text(size: 8pt, fill: muted, img.caption)) }
    ])))
  } else { for img in imgs { figure-block(img) } }
  row("문제", c.problem)
  if opt(c, "decision") != none { row("판단", c.decision) }
  row("구현", c.implementation)
  if opt(c, "code") != none { v(6pt); codeblock(c.code) }
  // limits stay in the Notion card for interview prep; they are not printed
  if opt(c, "links") != none {
    v(6pt)
    text(size: 8pt, fill: muted)[근거: #c.links.map(l => link(l.url, l.label)).join(" · ")]
  }
}

#let project(p, cs) = {
  // the project header, intro and contributions stay on one page instead of leaving the title alone at a page end
  block(above: 30pt, breakable: false, sticky: true, {
  block(below: 6pt, grid(columns: (auto, 1fr), column-gutter: 8pt, align: horizon,
    text(size: 15pt, weight: "bold", fill: primary, p.name), line(length: 100%, stroke: 1pt + primary)))
  text(size: 8.5pt, fill: muted)[#p.label · #p.period]
  if opt(p, "stack") != none { linebreak(); text(size: 8.5pt, fill: muted, p.stack) }
  for para in p.intro { block(above: 7pt, rich(para)) }
  if opt(p, "links") != none { block(above: 5pt, text(size: 8.5pt)[#p.links.map(l => link(l.url, l.label)).join(" · ")]) }
  // projects whose work is shown as cases skip this list: it would only repeat the case titles
  if opt(p, "contributions") != none { heading-block("주요 기여 및 역할"); bullets(p.contributions) }
  })
  if cs.len() > 0 {
    block(above: 20pt, below: 0pt, sticky: true, text(size: 11.5pt, weight: "bold", fill: accent)[트러블슈팅 및 기술적 해결 경험])
    for c in cs { case(c, 0, 0, flow: true) }
  }
}

#let portfolio(d) = {
  set document(title: "박건우 포트폴리오", author: "박건우")
  set page(paper: "a4", margin: (x: 16mm, top: 13mm, bottom: 14mm), footer: context [
    #set text(size: 8.5pt, fill: muted)
    박건우 · Engineering Portfolio #h(1fr) #counter(page).display()
  ])
  set text(font: "Noto Sans KR", size: 9.8pt, fill: rgb("24313d"), lang: "ko")
  set par(leading: 0.9em, spacing: 10pt)
  set list(marker: text(fill: accent)[•], indent: 4pt, body-indent: 6pt, spacing: 9pt)
  show link: set text(fill: accent)
  // keep Korean words whole at line breaks (like CSS word-break: keep-all)
  show regex("[가-힣][가-힣·]*[가-힣]|[가-힣]"): it => box(it)

  // compact header: the first case starts on the same page
  grid(
    columns: (1fr, auto),
    align: (left + bottom, right + bottom),
    stack(dir: ttb, spacing: 4pt, text(size: 22pt, weight: "bold", fill: primary)[박건우 포트폴리오], ..if opt(d, "role") != none { (text(size: 9.5pt, fill: muted, d.role),) }),
    text(size: 8.5pt)[
      #link("mailto:ceh20002@naver.com")[ceh20002\@naver.com] · 010-9473-7427
      #linebreak()
      #link("https://github.com/pigpgw")[GitHub] · #link("https://www.pigpgw.cloud/")[기술 블로그]
    ],
  )
  if opt(d, "headline") != none { block(above: 8pt, below: 4pt, text(size: 11pt, weight: "bold", fill: primary, rich(d.headline))) }
  if opt(d, "summary") != none { text(size: 9pt, bullets(d.summary)) }
  v(6pt)
  let total = d.cases.len()
  if opt(d, "projects") == none {
    for (i, c) in d.cases.enumerate() { case(c, i + 1, total) }
  } else {
    for p in d.projects { project(p, d.cases.filter(c => p.cases.any(k => c.title.contains(k)))) }
  }
}
