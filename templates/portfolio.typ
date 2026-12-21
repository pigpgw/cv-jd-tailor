// Fixed portfolio layout: a compact header, then one page per case. At most 3 pages (build.py enforces).
// Fixed portfolio layout. Do not edit per application: write 박건우_포트폴리오.toml instead.
// Content strings are plain text; only *...* (bold) is interpreted. Image paths are repo-root paths ("/assets/...").

#let accent = rgb("176b68")
#let primary = rgb("243b53")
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

#let heading-block(title, color: primary) = block(above: 11pt, below: 6pt, sticky: true, stack(dir: ltr, spacing: 5pt, box(width: 3pt, height: 10pt, fill: color, radius: 1pt), text(fill: color, weight: "bold", size: 10.5pt, title)))

#let metrics(rows) = table(
  columns: (1.4fr, 1fr, 1fr, 2fr),
  stroke: 0.5pt + border,
  inset: 5pt,
  fill: (_, y) => if y == 0 { rgb("eef3f5") },
  table.header(..("지표", "전", "후", "측정 조건").map(h => text(size: 8.5pt, weight: "bold", fill: primary, h))),
  ..rows.map(m => (
    text(size: 8.5pt, m.name),
    text(size: 8.5pt, m.before),
    text(size: 8.5pt, weight: "bold", fill: accent, m.after),
    text(size: 8pt, fill: muted, m.condition),
  )).flatten(),
)

#let codeblock(c) = block(width: 100%, inset: 7pt, fill: rgb("f6f8fa"), stroke: 0.5pt + border, radius: 3pt, breakable: false)[
  #set text(font: "DejaVu Sans Mono", size: 8pt)
  #set par(leading: 0.4em)
  #if opt(c, "caption") != none { text(font: "Noto Sans KR", size: 8pt, fill: muted, c.caption + if opt(c, "reconstructed") == true { " · 재구성 코드" } else { "" }); v(2pt) }
  #raw(c.source, lang: c.at("lang", default: none), block: true)
]

#let figure-block(img) = block(above: 7pt, breakable: false, width: 100%)[
  #align(center, image(img.path, width: 100%, height: 88mm, fit: "contain"))
  #if opt(img, "caption") != none { align(center, text(size: 8pt, fill: muted, img.caption)) }
]

#let case(c, n, total) = {
  if n > 1 { pagebreak() } else { line(length: 100%, stroke: 1pt + primary); v(6pt) }
  text(size: 8.5pt, fill: primary, weight: "bold")[CASE #if n < 10 [0]#str(n) #h(8pt) #c.label]
  v(4pt)
  text(size: 15pt, weight: "bold", fill: primary, c.title)
  v(3pt)
  text(size: 8.5pt, fill: muted)[#c.period · 본인 담당: #c.role]
  if opt(c, "stack") != none { linebreak(); text(size: 8.5pt, fill: muted, c.stack) }
  v(4pt)
  line(length: 100%, stroke: 0.7pt + border)
  if opt(c, "context") != none { block(above: 7pt, text(size: 9.5pt, fill: muted, rich(c.context))) }
  // result first: the reader sees the outcome before the detail
  block(above: 9pt, width: 100%, inset: (x: 10pt, y: 8pt), fill: accent.lighten(92%), stroke: (left: 3pt + accent), radius: (right: 3pt))[
    #text(weight: "bold", fill: accent, size: 10.5pt)[결과]
    #v(2pt)
    #if opt(c, "metrics") != none { metrics(c.metrics); v(4pt) }
    #bullets(c.result)
  ]
  if opt(c, "decision") != none {
    grid(columns: (1fr, 1fr), column-gutter: 14pt,
      [#heading-block("문제") #bullets(c.problem)],
      [#heading-block("판단") #bullets(c.decision)])
  } else { heading-block("문제"); bullets(c.problem) }
  heading-block("구현")
  bullets(c.implementation)
  if opt(c, "code") != none { v(6pt); codeblock(c.code) }
  if opt(c, "limits") != none { heading-block("한계와 다음 단계", color: muted); bullets(c.limits) }
  for img in c.at("images", default: ()) { figure-block(img) }
  if opt(c, "links") != none {
    v(6pt)
    text(size: 8pt, fill: muted)[근거: #c.links.map(l => link(l.url, l.label)).join(" · ")]
  }
}

#let portfolio(d) = {
  set document(title: "박건우 포트폴리오", author: "박건우")
  set page(paper: "a4", margin: (x: 16mm, top: 13mm, bottom: 14mm), footer: context [
    #set text(size: 8.5pt, fill: muted)
    박건우 · Engineering Portfolio #h(1fr) #counter(page).display()
  ])
  set text(font: "Noto Sans KR", size: 9.8pt, fill: rgb("24313d"), lang: "ko")
  set par(leading: 0.72em, spacing: 8pt)
  set list(marker: text(fill: accent)[•], indent: 4pt, body-indent: 6pt, spacing: 7pt)
  show link: set text(fill: accent)
  // keep Korean words whole at line breaks (like CSS word-break: keep-all)
  show regex("[가-힣][가-힣·]*[가-힣]|[가-힣]"): it => box(it)

  // compact header: the first case starts on the same page
  grid(
    columns: (1fr, auto),
    align: (left + bottom, right + bottom),
    stack(dir: ttb, spacing: 4pt, text(size: 22pt, weight: "bold", fill: primary)[박건우], text(size: 9.5pt, fill: muted, d.role)),
    text(size: 8.5pt)[
      #link("mailto:ceh20002@naver.com")[ceh20002\@naver.com] · 010-9473-7427
      #linebreak()
      #link("https://github.com/pigpgw")[GitHub] · #link("https://www.pigpgw.cloud/")[기술 블로그]
    ],
  )
  block(above: 8pt, below: 4pt, text(size: 11pt, weight: "bold", fill: primary, rich(d.headline)))
  if opt(d, "summary") != none { text(size: 9pt, bullets(d.summary)) }
  v(6pt)
  let total = d.cases.len()
  for (i, c) in d.cases.enumerate() { case(c, i + 1, total) }
}
