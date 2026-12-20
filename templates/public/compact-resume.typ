#let accent = rgb("#1f5f7a")
#let subtle = luma(46%)
#let rule = luma(90%)
#let entry-columns = (75pt, 1fr)
#let entry-gutter = 8pt

#let section(title, roomy: false) = block(sticky: true)[
  #v(if roomy { 0.82em } else { 0.54em })
  #text(size: if roomy { 11.1pt } else { 10.8pt }, weight: "bold", fill: accent)[#title]
  #v(-0.46em)
  #line(length: 100%, stroke: 0.5pt + rule)
  #v(if roomy { 0.34em } else { 0.2em })
]

#let evenly-spaced-section(title) = block(sticky: true, above: 11pt, below: 8pt)[
  #stack(
    dir: ttb,
    spacing: 4pt,
    text(size: 10.8pt, weight: "bold", fill: accent, title),
    line(length: 100%, stroke: 0.5pt + rule),
  )
]

#let entry(date, role, title, meta, body, roomy: false, description: none, compact: false) = block(breakable: true)[
  #grid(
    columns: entry-columns,
    gutter: entry-gutter,
    [
      #text(size: if roomy { 8.2pt } else { 7.7pt }, weight: "semibold", fill: subtle)[#date]
      #if role != none [
        #linebreak()
        #text(size: if roomy { 7.8pt } else { 7.4pt }, fill: accent)[#role]
      ]
    ],
    [
      #set block(spacing: 0.55em) if compact
      #text(size: if roomy { 9.8pt } else { 9.2pt }, weight: "bold")[#title]
      #if meta != none [
        #linebreak()
        #text(size: if roomy { 8.2pt } else { 7.7pt }, fill: subtle)[#meta]
      ]
      #if description != none [
        #linebreak()
        #text(size: if roomy { 8.2pt } else { 7.7pt }, fill: subtle)[#description]
      ]
      #if not compact or body != [] {
        v(if roomy { 0.28em } else { 0.18em })
      }
      #body
    ],
  )
  #v(if roomy { 0.6em } else { 0.36em })
]

#let fact-section(title, body) = block(breakable: true)[
    #text(size: 8.8pt, weight: "bold", fill: accent)[#title]
    #v(-0.38em)
    #line(length: 100%, stroke: 0.5pt + rule)
    #v(0.18em)
    #set text(size: 7.7pt)
    #set list(spacing: 0.34em)
    #body
]

#let vertical-fact-list(items, roomy: false, balanced-spacing: false) = {
  set list(spacing: if balanced-spacing { 0.5em } else { 0.34em })
  let label-size = if roomy { 9.8pt } else { 9.2pt }
  let rows = items.map(((label, value)) => (
    text(size: label-size, weight: "bold", fill: accent, label),
    pad(top: 1pt, value),
  )).flatten()
  grid(
    columns: entry-columns,
    column-gutter: entry-gutter,
    align: top + left,
    inset: (x: 0pt, y: if balanced-spacing { 3.5pt } else { 4pt }),
    grid.hline(stroke: 0.5pt + rule),
    ..rows,
  )
}

#let render(role: none, headline: none, evidence: none, career: none, projects: none, activities: none, education: none, military: none, certifications: none, language: none, awards: none, roomy: false, four-column-facts: false, vertical-facts: false, balanced-spacing: false) = {
  let page-margin = if balanced-spacing { (x: 16mm, top: 15mm, bottom: 10mm) } else { (x: 16mm, y: 10mm) }
  set page(paper: "a4", margin: page-margin)
  let body-size = if roomy or vertical-facts { 9pt } else { 8.15pt }
  set text(lang: "ko", size: body-size, fill: luma(14%), font: ("Apple SD Gothic Neo"), fallback: true)
  set par(justify: false, leading: if roomy { 0.86em } else { 0.82em })
  let bullet-spacing = if balanced-spacing or roomy { 0.62em } else { 0.5em }
  set list(marker: [•], indent: 0.1em, body-indent: 0.5em, spacing: bullet-spacing)
  show link: set text(fill: accent)
  let heading = if balanced-spacing { evenly-spaced-section } else { section.with(roomy: roomy) }

  [
    #grid(
      columns: (1fr, auto),
      align: (left, bottom),
      if vertical-facts {
        stack(
          dir: ttb,
          spacing: 5pt,
          text(size: 23pt, weight: "bold")[박건우],
          text(size: 10.3pt, fill: subtle, role),
        )
      } else [
        #text(size: 22pt, weight: "bold")[박건우]
        #v(0.06em)
        #text(size: 10.3pt, fill: subtle)[#role]
      ],
      [
        #text(size: 8.3pt)[
          #link("mailto:ceh20002@naver.com")[ceh20002\@naver.com] · 010-9473-7427
          #linebreak()
          #link("https://github.com/pigpgw")[GitHub] · #link("https://www.pigpgw.cloud/")[기술 블로그]
        ]
      ],
    )
    #v(0.56em)
    #text(size: 10.4pt, weight: "bold")[#headline]

    #heading("핵심 기술 근거")
    #evidence

    #heading("경력")
    #career

    #heading("프로젝트")
    #projects

    #heading("교육 · 활동")
    #activities

    #heading("학력")
    #education

    #if vertical-facts [
      #v(5pt)
      #vertical-fact-list(
        (("병역", military), ("어학", language), ("자격", certifications), ("수상", awards)),
        roomy: roomy,
        balanced-spacing: balanced-spacing,
      )
    ] else if four-column-facts [
      #grid(
        columns: (1.05fr, 0.75fr, 1.25fr, 1.55fr),
        gutter: 9pt,
        [#fact-section("병역", military)],
        [#fact-section("어학", language)],
        [#fact-section("자격", certifications)],
        [#fact-section("수상", awards)],
      )
    ] else [
      #grid(
        columns: (0.8fr, 1fr, 1.55fr),
        gutter: 12pt,
        [
          #fact-section("병역", military)
          #v(0.42em)
          #fact-section("어학", language)
        ],
        [
          #fact-section("자격", certifications)
        ],
        [
          #fact-section("수상", awards)
        ],
      )
    ]
  ]
}
