import re

from scrapling import Selector


def clean_html(html: str | None) -> str | None:
    """排除脚本与样式，保留原文段落。"""
    if not html:
        return None
    if "<" not in html:
        return html.strip() or None
    document = Selector(re.sub(r"(?i)<br\s*/?>|</(?:p|div|li|tr)>", "\n", html))
    text = "".join(
        document.xpath(
            "//text()[not(ancestor::style or ancestor::script or ancestor::head)]"
        ).getall()
    )
    return (
        "\n\n".join(
            " ".join(line.split()) for line in text.splitlines() if line.strip()
        )
        or None
    )


def extract_links(html: str | None) -> list[str]:
    return Selector(html).css("a::attr(href)").getall() if html else []
