// Fixed resume layout. Do not edit per application: write 박건우_이력서.toml instead.
// Content strings are plain text; only *...* (bold) is interpreted.
// Single column: each entry is "title ........ period" / meta line / bullets.

#let ink = rgb("1f2933")
#let accent = rgb("1f5f7a")
#let subtle = rgb("6b7785")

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

// "*제목*  설명 [기술블로그](https://...)": bold title (link beside it), the technique on the line below
#let item(s) = {
  let url = s.match(regex("\\s*\\[([^\\]]+)\\]\\((https?://\\S+)\\)$"))
  if url != none { s = s.slice(0, url.start) }
  let parts = s.split("*")
  if s.starts-with("*") and parts.len() >= 3 {
    let rest = parts.slice(2).join("*").trim()
    // title and its technique never split across pages
    block(breakable: false, below: 0pt, {
      block(below: 0pt, {
        strong(parts.at(1))
        if url != none [ #link(url.captures.at(1), text(size: 8.5pt, "[" + url.captures.at(0) + "]"))]
      })
      if rest != "" { block(above: 4pt, below: 0pt, text(fill: ink.lighten(15%), rich(rest))) }
    })
  } else { rich(s) }
}
#let bullets(items) = block(above: 8pt, list(..items.map(item)))

#let section(title) = block(sticky: true, above: 22pt, below: 11pt, stack(
  dir: ttb,
  spacing: 4pt,
  text(size: 12pt, weight: "bold", fill: accent, title),
  line(length: 100%, stroke: 1pt + accent),
))

// title (left) and period (right) on one line
#let head(title, period, size: 10.5pt, fill: ink) = grid(
  columns: (1fr, auto),
  align: (left + bottom, right + bottom),
  text(size: size, weight: "bold", fill: fill, title),
  text(size: 8.5pt, fill: subtle, period),
)

#let meta(..parts) = {
  let items = parts.pos().filter(p => p != none)
  if items.len() > 0 { block(above: 5pt, below: 0pt, text(size: 8.5pt, fill: subtle, items.join("  |  "))) }
}

#let note(value) = if value != none { block(above: 5pt, below: 0pt, text(fill: ink, value)) }

#let entry(e) = block(breakable: true, above: 16pt, below: 0pt, {
  // header lines stay with the first bullet: no orphaned project title at a page end
  block(sticky: true, below: 0pt, { head(e.title, e.period); meta(opt(e, "kind")); note(opt(e, "summary")); meta(opt(e, "stack")) })
  if opt(e, "bullets") != none { bullets(e.bullets) }
})

// activities / education: one compact row "title  summary ........ period"
#let row(e) = block(breakable: false, above: 9pt, below: 0pt, grid(
  columns: (1fr, auto),
  column-gutter: 10pt,
  align: (left + top, right + top),
  [#text(weight: "bold", e.title)#if opt(e, "summary") != none [ #h(6pt) #text(size: 8.5pt, fill: subtle, e.summary)]],
  text(size: 8.5pt, fill: subtle, e.period),
))

#let group(g) = block(breakable: true, above: 15pt, below: 0pt, {
  block(sticky: true, below: 0pt, { head(g.name, if opt(g, "period") != none { g.period } else { "" }, size: 10.5pt, fill: accent); note(opt(g, "summary")); meta(opt(g, "stack")) })
  bullets(g.bullets)
})

#let fact(item) = {
  let parts = item.split(" · ")
  let (name, date) = if parts.len() > 1 { (parts.slice(0, -1), parts.last()) } else { (parts, "") }
  grid(
    columns: (1fr, auto),
    column-gutter: 10pt,
    align: (left + top, right + top),
    [#text(weight: "bold", name.first())#if name.len() > 1 [ #h(6pt) #text(size: 8.5pt, fill: subtle, name.slice(1).join(" · "))]],
    text(size: 8.5pt, fill: subtle, date),
  )
}

#let resume(d) = {
  set document(title: "박건우 이력서", author: "박건우")
  set page(paper: "a4", margin: (x: 17mm, top: 15mm, bottom: 12mm))
  set text(lang: "ko", size: 9.5pt, fill: ink, font: "Noto Sans KR")
  set par(justify: false, leading: 0.9em)
  set list(marker: text(fill: subtle)[•], indent: 2pt, body-indent: 6pt, spacing: 10pt)
  show link: set text(fill: accent)
  // keep Korean words whole at line breaks (like CSS word-break: keep-all)
  show regex("[가-힣][가-힣·]*[가-힣]|[가-힣]"): it => box(it)

  let photo = opt(d, "photo")
  grid(
    columns: if photo != none { (auto, 1fr, auto) } else { (1fr, auto) },
    column-gutter: 5mm,
    align: if photo != none { (left, bottom, bottom) } else { (left, bottom) },
    ..if photo != none { (box(clip: true, radius: 2pt, image(photo, width: 20mm, height: 26mm, fit: "cover")),) },
    stack(dir: ttb, spacing: 6pt, text(size: 22pt, weight: "bold")[박건우], text(size: 10.5pt, fill: subtle, d.role)),
    align(right, text(size: 8.8pt)[
      #link("mailto:ceh20002@naver.com")[ceh20002\@naver.com] · 010-9473-7427
      #linebreak()
      #link("https://github.com/pigpgw")[github.com/pigpgw] · #link("https://www.pigpgw.cloud/")[기술 블로그]
    ]),
  )
  block(above: 12pt, below: 0pt, text(size: 10.5pt, weight: "bold", rich(d.headline)))

  if opt(d, "motivation") != none {
    section("지원동기")
    for (i, m) in d.motivation.enumerate() {
      if i > 0 { v(0.3em) }
      par(rich(m))
    }
  }

  if opt(d, "evidence") != none {
  section("핵심 역량")
  list(spacing: 9pt, ..d.evidence.map(e => [#text(weight: "bold", fill: accent, e.label) #h(6pt) #rich(e.text)#if opt(e, "link") != none [ #link(e.link)[(관련 글)]]]))
  }

  if opt(d, "career") != none {
    section("경력")
    for (n, e) in d.career.enumerate() {
      block(breakable: true, above: if n == 0 { 0pt } else { 14pt }, below: 0pt, {
        head(e.title, e.period)
        meta(opt(e, "kind"), opt(e, "stack"))
        note(opt(e, "summary"))
        for g in e.at("groups", default: ()) { group(g) }
        if opt(e, "bullets") != none { bullets(e.bullets) }
      })
    }
  }

  if opt(d, "projects") != none {
    section("프로젝트")
    for (n, e) in d.projects.enumerate() { if n == 0 { block(above: 0pt, entry(e)) } else { entry(e) } }
  }

  if opt(d, "activities") != none {
    section("교육 · 활동")
    for (n, e) in d.activities.enumerate() {
      block(breakable: true, above: if n == 0 { 0pt } else { 14pt }, below: 0pt, {
        block(sticky: true, below: 0pt, row(e))
        if opt(e, "bullets") != none { bullets(e.bullets) }
      })
    }
  }

  section("학력")
  for (n, e) in d.education.enumerate() { if n == 0 { block(above: 0pt, row(e)) } else { row(e) } }

  // one section each; an item "이름 · 기관 · 날짜" renders as "이름  기관 ........ 날짜"
  for (title, items) in (("자격증", d.certifications), ("어학", d.language), ("수상", d.awards), ("병역", d.military)) {
    if items.len() > 0 {
      section(title)
      for (n, item) in items.enumerate() { block(above: if n == 0 { 0pt } else { 9pt }, fact(item)) }
    }
  }
}
