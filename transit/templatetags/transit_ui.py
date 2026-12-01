"""Small UI helpers for templates: {% icon "bus" %} renders an inline line icon."""
from django import template
from django.utils.html import format_html
from django.utils.safestring import mark_safe

register = template.Library()

# 24x24 line icons, drawn with the current text colour (see .icon in style.css)
ICONS = {
    "bus": '<rect x="5" y="3" width="14" height="15" rx="3"/><path d="M5 11h14"/><path d="M8 18v3M16 18v3"/>'
           '<circle cx="8.5" cy="14.5" r=".6"/><circle cx="15.5" cy="14.5" r=".6"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
    "locate": '<circle cx="12" cy="12" r="3"/><circle cx="12" cy="12" r="7"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3"/>',
    "map": '<path d="M3 6.5 9 4l6 2.5L21 4v13.5L15 20l-6-2.5L3 20z"/><path d="M9 4v13.5M15 6.5V20"/>',
    "route": '<circle cx="6" cy="18" r="2.5"/><circle cx="18" cy="6" r="2.5"/>'
             '<path d="M8.5 18H16a3 3 0 0 0 0-6H8a3 3 0 0 1 0-6h7.5"/>',
    "pin": '<path d="M19 10c0 5.5-7 11-7 11s-7-5.5-7-11a7 7 0 0 1 14 0z"/><circle cx="12" cy="10" r="2.5"/>',
    "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "chevron-right": '<path d="m9 6 6 6-6 6"/>',
    "chevron-down": '<path d="m6 9 6 6 6-6"/>',
    "logout": '<path d="M15 4h3a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-3"/><path d="m10 16-4-4 4-4M6 12h10"/>',
    "steering": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="2"/><path d="M3.5 10.5 10 12M14 12l6.5-1.5M12 14v7"/>',
    "settings": '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M2 12h3M19 12h3M4.9 19.1 7 17M17 7l2.1-2.1"/>',
    # mark categories
    "tree": '<path d="M12 3 6.5 10.5h3L5 17h14l-4.5-6.5h3z"/><path d="M12 17v4"/>',
    "coffee": '<path d="M4 9h12v5a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5z"/><path d="M16 10h1.5a2.5 2.5 0 0 1 0 5H16"/><path d="M8 3v3M12 3v3"/>',
    "card": '<rect x="3" y="6" width="18" height="12" rx="2"/><path d="M3 10.5h18M7 14.5h4"/>',
    "cross": '<path d="M9.5 4h5v5.5H20v5h-5.5V20h-5v-5.5H4v-5h5.5z"/>',
    "bag": '<path d="M6 8h12l-1 12H7z"/><path d="M9 8a3 3 0 0 1 6 0"/>',
}


@register.simple_tag
def icon(name, css_class=""):
    """Inline SVG icon; decorative, so hidden from screen readers (the link or button carries the text)."""
    return format_html(
        '<svg class="icon {}" viewBox="0 0 24 24" aria-hidden="true" focusable="false">{}</svg>',
        css_class, mark_safe(ICONS[name]),
    )


# Mark categories get a colour and an icon by name, so admins can still add any category:
# names that match nothing keep their emoji on a neutral tile.
CATEGORY_STYLES = [
    (("park", "garden", "парк"), "tree", "#2f6b2f", "#e3efdf"),
    (("cafe", "café", "coffee", "кафе"), "coffee", "#8a4a1c", "#f4e6da"),
    (("atm", "bank", "банк"), "card", "#2349d6", "#e2e8fb"),
    (("pharmacy", "apteka", "аптека"), "cross", "#c2202f", "#f9e2e4"),
    (("shop", "store", "market", "магазин"), "bag", "#7a3fc2", "#ede4f9"),
]
DEFAULT_CATEGORY_STYLE = {"icon": None, "color": "#55594f", "tint": "#ebe7de"}


def category_style(category):
    name = category.name.lower()
    for words, icon_name, color, tint in CATEGORY_STYLES:
        if any(w in name for w in words):
            return {"icon": icon_name, "color": color, "tint": tint}
    return dict(DEFAULT_CATEGORY_STYLE)


@register.filter
def category_vars(category):
    """CSS variables for a category's colours: style="{{ cat|category_vars }}"."""
    st = category_style(category)
    return f"--cat: {st['color']}; --cat-tint: {st['tint']}"


@register.simple_tag
def category_tile(category, css_class="cat-tile"):
    """Square tile with the category icon (or its emoji) in the category colours."""
    st = category_style(category)
    inner = icon(st["icon"]) if st["icon"] else category.icon
    return format_html('<span class="{}" style="{}">{}</span>', css_class, category_vars(category), inner)
