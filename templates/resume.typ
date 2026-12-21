// Fixed resume layout. Do not edit per application: write 박건우_이력서.toml instead.
// Content strings are plain text; only *...* (bold) is interpreted.

#let accent = rgb("#1f5f7a")
#let subtle = luma(46%)
#let rule = luma(90%)
#let label-width = 75pt
#let gutter = 8pt

#let opt(d, key) = {
  let v = d.at(key, default: none)
  if v == "" or v == () { none } else { v }
}

// "*굵게*" -> bold, everything else literal text (no Typst markup, so ~ # _ are safe).
#let rich(s) = {
  for (i, part) in s.split("*").enumerate() {
    if calc.odd(i) { strong(part) } else { text(part) }
  }
}

#let bullets(items) = list(..items.map(rich))

#let section(title) = block(sticky: true, above: 14pt, below: 8pt, stack(
  dir: ttb,
  spacing: 4pt,
  text(size: 11.5pt, weight: "bold", fill: accent, title),
  line(length: 100%, stroke: 0.8pt + accent.lighten(55%)),
))

#let meta-line(value) = if value != none {
  block(above: 4.5pt, below: 0pt, text(size: 8pt, fill: subtle, value))
}

#let entry(e, body: none) = block(breakable: true, below: 0.9em, grid(
  columns: (label-width, 1fr),
  column-gutter: gutter,
  [
    #text(size: 7.7pt, weight: "semibold", fill: subtle, e.period)
    #if opt(e, "kind") != none [
      #linebreak()
      #text(size: 7.4pt, fill: accent, e.kind)
    ]
  ],
  [
    #set block(spacing: 0.55em)
    #text(size: 9.8pt, weight: "bold", e.title)
    #meta-line(opt(e, "stack"))
    #meta-line(opt(e, "summary"))
    #if body != none { v(0.35em); body }
  ],
))

#let group(g) = block(breakable: true, inset: (left: 7pt), stroke: (left: 1.6pt + accent.lighten(50%)), [
  #text(size: 9.6pt, weight: "bold", fill: accent, g.name)#if opt(g, "period") != none [ #h(4pt) #text(size: 8pt, weight: "regular", fill: subtle, g.period)]
  #meta-line(opt(g, "stack"))
  #meta-line(opt(g, "summary"))
  #v(0.3em)
  #bullets(g.bullets)
])

#let facts(rows) = {
  set list(spacing: 0.5em)
  grid(
    columns: (label-width, 1fr),
    column-gutter: gutter,
    align: top + left,
    inset: (x: 0pt, y: 3.5pt),
    grid.hline(stroke: 0.5pt + rule),
    ..rows.filter(((_, items)) => items.len() > 0).map(((label, items)) => (
      text(size: 9.2pt, weight: "bold", fill: accent, label),
      pad(top: 1pt, bullets(items)),
    )).flatten(),
  )
}

#let resume(d) = {
  set document(title: "박건우 이력서", author: "박건우")
  set page(paper: "a4", margin: (x: 16mm, top: 15mm, bottom: 10mm))
  set text(lang: "ko", size: 9.3pt, fill: luma(14%), font: "Noto Sans KR")
  set par(justify: false, leading: 0.78em)
  set list(marker: text(fill: accent)[•], indent: 0.1em, body-indent: 0.55em, spacing: 0.85em)
  show link: set text(fill: accent)
  // keep Korean words whole at line breaks (like CSS word-break: keep-all)
  show regex("[가-힣][가-힣·]*[가-힣]|[가-힣]"): it => box(it)

  let photo = opt(d, "photo")
  grid(
    columns: if photo != none { (auto, 1fr, auto) } else { (1fr, auto) },
    column-gutter: 5mm,
    align: if photo != none { (left, bottom, bottom) } else { (left, bottom) },
    ..if photo != none { (box(clip: true, radius: 1.5pt, image(photo, width: 19mm, height: 25mm, fit: "cover")),) },
    stack(dir: ttb, spacing: 5pt, text(size: 23pt, weight: "bold")[박건우], text(size: 10.3pt, fill: subtle, d.role)),
    text(size: 8.3pt)[
      #link("mailto:ceh20002@naver.com")[ceh20002\@naver.com] · 010-9473-7427
      #linebreak()
      #link("https://github.com/pigpgw")[GitHub] · #link("https://www.pigpgw.cloud/")[기술 블로그]
    ],
  )
  v(0.56em)
  text(size: 10.4pt, weight: "bold", rich(d.headline))

  if opt(d, "motivation") != none {
    section("지원동기")
    for (i, m) in d.motivation.enumerate() {
      if i > 0 { v(0.25em) }
      par(rich(m))
    }
  }

  section("핵심 기술 근거")
  grid(
    columns: (label-width + 30pt, 1fr),
    column-gutter: gutter,
    row-gutter: 9pt,
    ..d.evidence.map(e => (
      text(size: 9.3pt, weight: "bold", fill: accent, e.label),
      [#rich(e.text)#if opt(e, "link") != none [ #text(fill: accent, link(e.link)[(관련 글)])]],
    )).flatten(),
  )

  if opt(d, "career") != none {
    section("경력")
    for e in d.career {
      entry(e, body: {
        for (i, g) in e.at("groups", default: ()).enumerate() {
          if i > 0 { v(0.7em) }
          group(g)
        }
        if opt(e, "bullets") != none { bullets(e.bullets) }
      })
    }
  }

  if opt(d, "projects") != none {
    section("프로젝트")
    for e in d.projects { entry(e, body: bullets(e.bullets)) }
  }

  if opt(d, "activities") != none {
    section("교육 · 활동")
    for e in d.activities { entry(e, body: if opt(e, "bullets") != none { bullets(e.bullets) }) }
  }

  section("학력")
  for e in d.education { entry(e) }

  v(5pt)
  facts((
    ("병역", d.military),
    ("어학", d.language),
    ("자격", d.certifications),
    ("수상", d.awards),
  ))
}
