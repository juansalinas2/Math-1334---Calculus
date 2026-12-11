"""Group book sections without turning each reading page into a chapter.

Quarto books replace sidebar.contents with the chapter list. Keep native book
numbering and page navigation, then group its existing links in native details.
"""
import html as html_lib
import re
from urllib.parse import urlsplit

CHAPTERS = (
    ('limits-and-continuity.html', 'Limits and continuity'),
    ('derivatives.html', 'Derivatives'),
    ('applications-of-derivatives.html', 'Applications of derivatives'),
)
SUPPLEMENTS = ['limits-map.html', 'worksheets.html', 'self-checks.html', 'explore.html']
REFERENCE = ['definitions.html', 'theorems.html']


def rebuild_sidebar(html, page_name):
    match = re.search(r'<div class="sidebar-menu-container">[\s\S]*?</nav>', html)
    if not match:
        raise ValueError(f'Book sidebar missing: {page_name}')
    if 'class="book-nav-group"' in match[0]:
        return html
    leaves = {}
    hrefs = {}
    for leaf in re.findall(r'<li class="sidebar-item">[\s\S]*?</li>', match[0]):
        href = re.search(r'<a href="([^"]+)"', leaf)[1]
        name = urlsplit(html_lib.unescape(href)).path.rsplit('/', 1)[-1]
        if name == 'theorems.html':
            leaf = leaf.replace('Theorems</span>', 'Theorems &amp; rules</span>')
        leaves[name] = leaf
        hrefs[name] = href
        if name == page_name:
            leaves[name] = leaf.replace('<a ', '<a aria-current="page" ', 1)

    def group(title, children, parent=None):
        if parent:
            # Give the entire summary one job: expanding its chapter.
            link = re.search(r'<a\b[^>]*>([\s\S]*?)</a>', leaves[parent])
            label = '<span class="sidebar-item-text">' + link[1] + '</span>'
        else:
            label = f'<span class="sidebar-item-text">{html_lib.escape(title)}</span>'
        active = ' current-group' if page_name in children or page_name == parent else ''
        items = ''.join(leaves[name] for name in children)
        if parent:
            overview_title = 'Read the introduction' if parent == intro else 'Chapter overview'
            overview = re.sub(r'(<a\b[^>]*>)[\s\S]*?(</a>)', lambda m: m[1] + overview_title + m[2], leaves[parent], count=1)
            items = overview + items
        expanded = ' open' if active else ''
        return (f'<li class="sidebar-item sidebar-item-section{active}">'
                f'<details class="book-nav-group"{expanded}><summary aria-label="Expand or collapse {html_lib.escape(title)}">'
                f'{label}</summary><ul class="list-unstyled sidebar-section depth1">{items}</ul></details></li>')

    intro = '01-introduction.html'
    intro_children = []
    for anchor, title in [
        ('what-is-calculus', 'What is calculus?'),
        ('how-was-calculus-invented', 'How was calculus invented?'),
        ('how-do-we-use-calculus', 'How do we use calculus?'),
        ('what-will-we-learn-about-calculus', 'What will we learn?'),
    ]:
        key = 'intro-' + anchor
        leaves[key] = (f'<li class="sidebar-item"><a class="sidebar-item-text sidebar-link" '
                       f'href="{hrefs[intro]}#{anchor}">{title}</a></li>')
        intro_children.append(key)
    map_href = hrefs['index.html'].rsplit('index.html', 1)[0] + 'map/'
    map_link = (
        '<li class="sidebar-item"><div class="sidebar-item-container">'
        f'<a href="{map_href}" class="sidebar-item-text sidebar-link">'
        '<span class="menu-text">Calculus concept map</span></a></div></li>'
    )
    # Quarto lists the lessons after their overview in the order set by _quarto.yml.
    page_order = list(hrefs)
    boundaries = [page_order.index(overview) for overview, _ in CHAPTERS]
    boundaries.append(page_order.index('final-review.html'))
    chapter_menu = []
    chapter_context = ''
    for index, (overview, title) in enumerate(CHAPTERS):
        children = page_order[boundaries[index] + 1:boundaries[index + 1]]
        label = f'Chapter {index + 1}'
        chapter_menu.append(group(label, children, overview))
        if page_name in children:
            chapter_context = f'<p class="chapter-context"><a href="{hrefs[overview]}">{label} · {title}</a></p>'

    menu = (
        leaves['index.html']
        + group('Introduction', intro_children, intro)
        + ''.join(chapter_menu)
        + leaves['final-review.html']
        + '<li class="book-nav-label">LOOK UP</li>'
        + map_link
        + ''.join(leaves[name] for name in REFERENCE)
        + group('Study aids', SUPPLEMENTS)
        + leaves['lecture-pdfs.html']
        + group('Appendices', ['00-functions.html'])
    )
    html = html[:match.start()] + '<div class="sidebar-menu-container"><ul class="list-unstyled mt-1">' + menu + '</ul></div></nav>' + html[match.end():]
    if chapter_context:
        html = html.replace('<div class="quarto-title">', chapter_context + '<div class="quarto-title">', 1)
    return html
