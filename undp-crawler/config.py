"""八个来源、语言和访问参数。"""

from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

TIMEZONE = ZoneInfo("Asia/Bishkek")
LANGUAGES = ("kg", "ru", "en")
TIMEOUT = 15
STATIC_TIMEOUT = 20
ATTEMPTS = 3
EGOV = "https://egov.kg"
PARLIAMENT = "https://kenesh.kg"
BANK = "https://www.nbkr.kg/"
MINISTRIES = {
    "economy": "mineconom.gov.kg",
    "finance": "minfin.kg",
    "digital": "digital.gov.kg",
    "agriculture": "agro.gov.kg",
}
INSTITUTIONS = {
    "economy": "Ministry of Economy and Commerce",
    "finance": "Ministry of Finance",
    "digital": "Ministry of Digital Development and Innovative Technologies",
    "agriculture": "Ministry of Water Resources, Agriculture and Processing Industry",
    "nbkr": "National Bank of the Kyrgyz Republic",
    "cabinet": "Cabinet of Ministers",
    "parliament": "Parliament (Jogorku Kenesh)",
    "president": "President of the Kyrgyz Republic",
}
URLS = {
    source_id: [f"{EGOV}/ru/ministry/{source_id}/news", f"https://{host}/"]
    for source_id, host in MINISTRIES.items()
}
URLS["digital"].append("https://digital.gov.kg/novosti/")
URLS["economy"].append("https://egov.kg/en/ministry/economy")
URLS.update(
    nbkr=[
        "https://www.nbkr.kg/" + s
        for s in [
            "all_news.jsp?lang=RUS&news_type=news-main",
            "index.jsp?lang=RUS",
            "index.jsp?lang=ENG",
        ]
    ],
    cabinet=["https://www.gov.kg/" + s for s in ["ru/post/all", "ru", "en", ""]],
    parliament=["https://kenesh.kg/ru/posts/news", "https://kenesh.kg/"],
    president=["https://president.kg/ru/sobytiya", "https://president.kg/"],
)

ALLOWED_HOSTS = frozenset(
    urlsplit(url).netloc for group in URLS.values() for url in group
)
