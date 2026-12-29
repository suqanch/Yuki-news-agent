import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from scrapling import Selector

from collectors.publisher import parse_article, xml_urls
from discovery.routes import dated_links, feed_candidates
from discovery.survey import parse_feed
from discovery.watchlist import entries, sources
from storage.export import export_archive, validate_archive
from storage.files import write_json

DAY=date(2026,12,17)


class WatchlistTests(unittest.TestCase):
    def test_registry(self):
        rows=sources()
        self.assertEqual(len(rows),52)
        self.assertEqual(len({r["source_id"] for r in rows}),52)
        for row in rows:
            if row["source_type"]=="search":
                url,=entries(row,DAY)
                self.assertIn("after%3A2026-12-16",url)
                self.assertNotIn("when%3A1d",url)

    def test_atom_publication_boundary(self):
        feed=b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><link href="https://example.org/a"/><published>2026-12-16T18:00:00Z</published></entry><entry><link href="https://example.org/b"/><published>2026-12-17T18:00:00Z</published></entry><entry><link href="https://example.org/c"/><updated>2026-12-17T02:00:00Z</updated></entry></feed>'
        self.assertEqual(len(parse_feed(feed)),3)
        self.assertEqual(list(feed_candidates(feed,DAY)),[("https://example.org/a","2026-12-16T18:00:00Z")])

    def test_rss_offset(self):
        feed=b'<rss><channel><item><link>https://example.org/a</link><pubDate>Wed, 16 Dec 2026 18:00:00 GMT</pubDate></item></channel></rss>'
        self.assertEqual(len(list(feed_candidates(feed,DAY))),1)

    def test_sitemap_date_precedence(self):
        xml=b'<urlset xmlns="x" xmlns:n="y"><url><loc>https://example.org/a</loc><lastmod>2026-12-17</lastmod><n:news><n:publication_date>2026-12-16</n:publication_date></n:news></url></urlset>'
        self.assertEqual(list(xml_urls(xml)),[("https://example.org/a","2026-12-16","2026-12-17")])

    def test_cards_missing_date_does_not_shift(self):
        doc=Selector('<article><a href="/a">A</a></article><article><a href="/b">B</a><time datetime="2026-12-17"></time></article>')
        self.assertEqual(list(dated_links(doc,"article","time","a")),[("/b","2026-12-17")])

    def test_date_conflict_and_paywall(self):
        doc=Selector('''<html lang="ky"><head><script type="application/ld+json">
                      {"@type":"NewsArticle","datePublished":"2026-12-17T18:00:01Z","articleBody":"hidden","isAccessibleForFree":false}
                      </script><meta property="article:published_time" content="2026-12-17T17:59:59Z">
                      <meta name="description" content="public excerpt"></head><body><h1>Header</h1><div class="td-post-content">text</div></body></html>''')
        result=parse_article(doc,"knews")
        self.assertIsNone(result["date"])
        self.assertEqual(result["language"],"kg")
        self.assertEqual(result["body"],"public excerpt")
        self.assertEqual(result["status"],"snippet_only")

    def test_selector_failure_is_visible(self):
        doc=Selector("<html lang='ru'><h1>title</h1><div class='redesign'>other</div></html>")
        self.assertEqual(parse_article(doc,"knews")["status"],"headline_only")

    def test_zip_and_tampered_index(self):
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)
            article=dict(source_id="knews",article_id="one",published_at="2026-12-17",
                         date_evidence="JSON-LD datePublished",source_url="https://knews.kg/a",
                         content_status="full_text",content={"ru":"Жаңылык"})
            write_json(folder/"articles"/"knews-one.json",article)
            write_json(folder/"source_coverage.json",[{"source_id":"knews","article_count":1}])
            path=folder/"out.zip"
            self.assertEqual(export_archive(folder,path,DAY)["record_count"],1)
            with ZipFile(path,"a") as output:
                output.writestr("../bad.json","{}")
            with self.assertRaises(ValueError):
                validate_archive(path)
